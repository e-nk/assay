import uuid
from datetime import UTC, datetime
from typing import Any

from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from assay.db.models import Role, RoleStatus, Rubric, RubricStatus
from assay.services.exceptions import InvalidRoleState, RoleNotFound


def _thread(role_id: uuid.UUID) -> dict[str, Any]:
    return {"configurable": {"thread_id": str(role_id)}}


async def get_role(session: AsyncSession, role_id: uuid.UUID) -> Role:
    role = await session.scalar(
        select(Role).where(Role.id == role_id).options(selectinload(Role.rubrics))
    )
    if role is None:
        raise RoleNotFound(role_id)
    return role


async def _apply_result(session: AsyncSession, role: Role, result: dict[str, Any]) -> Role:
    """Copy what the graph produced into our tables."""
    if "__interrupt__" in result:
        content = result["__interrupt__"][0].value["rubric"]
        next_version = max((r.version for r in role.rubrics), default=0) + 1
        role.rubrics.append(Rubric(version=next_version, content=content))
        role.status = RoleStatus.AWAITING_REVIEW
    elif result.get("status") == "failed":
        role.status = RoleStatus.RUBRIC_FAILED
    await session.commit()
    return role


async def _run_graph(
    session: AsyncSession, graph: CompiledStateGraph, role: Role, graph_input: Any
) -> Role:
    try:
        result = await graph.ainvoke(graph_input, _thread(role.id))
    except Exception:
        role.status = RoleStatus.RUBRIC_FAILED
        await session.commit()
        raise
    return await _apply_result(session, role, result)


def _require_review(role: Role) -> None:
    if role.status != RoleStatus.AWAITING_REVIEW:
        raise InvalidRoleState(f"Role is '{role.status}', not awaiting review.")


async def create_role(
    session: AsyncSession, graph: CompiledStateGraph, title: str, spec: str
) -> Role:
    role = Role(title=title, spec=spec)
    session.add(role)
    await session.commit()
    role = await get_role(session, role.id)
    return await _run_graph(session, graph, role, {"role_spec": spec})


async def approve_rubric(
    session: AsyncSession, graph: CompiledStateGraph, role_id: uuid.UUID
) -> Role:
    role = await get_role(session, role_id)
    _require_review(role)
    await graph.ainvoke(Command(resume={"action": "approve"}), _thread(role.id))

    latest = role.rubrics[-1]
    latest.status = RubricStatus.APPROVED
    latest.approved_at = datetime.now(UTC)
    role.status = RoleStatus.RUBRIC_APPROVED
    await session.commit()
    return role


async def revise_rubric(
    session: AsyncSession, graph: CompiledStateGraph, role_id: uuid.UUID, feedback: str
) -> Role:
    role = await get_role(session, role_id)
    _require_review(role)

    latest = role.rubrics[-1]
    latest.status = RubricStatus.SUPERSEDED
    latest.feedback = feedback
    role.status = RoleStatus.DRAFTING_RUBRIC
    await session.commit()

    resume = Command(resume={"action": "revise", "feedback": feedback})
    return await _run_graph(session, graph, role, resume)


async def list_roles(session: AsyncSession) -> list[Role]:
    result = await session.scalars(select(Role).order_by(Role.created_at.desc()))
    return list(result)

import uuid
from collections.abc import Awaitable, Callable
from typing import Any

from langgraph.graph.state import CompiledStateGraph
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from assay.agents.examples.example_cv import write_example_cv
from assay.core.config import get_settings
from assay.db.models import ExampleCV, ExampleCVStatus, Rubric
from assay.services.exceptions import ExampleCVInProgress, ExampleCVNotFound
from assay.services.screenings import approved_rubric
from assay.worker.app import app as worker_app

EXAMPLE_TASK = "generate_example_cv"
PENDING = (ExampleCVStatus.QUEUED, ExampleCVStatus.RUNNING)

WriteCV = Callable[[dict[str, Any]], Awaitable[str]]


# --- Reading -------------------------------------------------------------------


async def latest_example(session: AsyncSession, role_id: uuid.UUID) -> ExampleCV:
    """The newest example CV for the role's approved rubric."""
    rubric = await approved_rubric(session, role_id)
    example = await session.scalar(
        select(ExampleCV)
        .where(ExampleCV.rubric_id == rubric.id)
        .order_by(ExampleCV.created_at.desc())
        .limit(1)
    )
    if example is None:
        raise ExampleCVNotFound(f"No example CV yet for role {role_id}.")
    return example


# --- Queueing (API side) -------------------------------------------------------


async def queue_example(session: AsyncSession, role_id: uuid.UUID) -> ExampleCV:
    rubric = await approved_rubric(session, role_id)
    busy = await session.scalar(
        select(ExampleCV.id)
        .where(ExampleCV.rubric_id == rubric.id, ExampleCV.status.in_(PENDING))
        .limit(1)
    )
    if busy is not None:
        raise ExampleCVInProgress("An example CV is already being written for this rubric.")

    example = ExampleCV(rubric_id=rubric.id, model=get_settings().agent_model)
    session.add(example)
    await session.commit()

    try:
        await worker_app.configure_task(name=EXAMPLE_TASK).defer_async(example_id=str(example.id))
    except Exception as exc:
        example.status = ExampleCVStatus.FAILED
        example.error = f"Could not queue job: {exc}"[:2000]
        await session.commit()
        raise
    return example


# --- Running (worker side) -----------------------------------------------------


def _in_rubric_order(rubric: dict[str, Any], scores: list[dict[str, Any]]) -> list[dict]:
    by_id = {s["criterion_id"]: s for s in scores}
    rows = []
    for c in rubric["criteria"]:
        s = by_id.get(c["id"], {})
        rows.append(
            {
                "criterion_id": c["id"],
                "score": s.get("score"),
                "evidence": s.get("evidence", []),
                "reasoning": s.get("reasoning", ""),
                "error": s.get("error"),
            }
        )
    return rows


async def run_example(
    session: AsyncSession,
    graph: CompiledStateGraph,
    example_id: uuid.UUID,
    write_cv: WriteCV = write_example_cv,
) -> None:
    """Write the example CV, screen it with the real screener, and store both."""
    example = await session.get(ExampleCV, example_id)
    if example is None:
        raise ExampleCVNotFound(f"Example CV {example_id} not found")
    if example.status == ExampleCVStatus.COMPLETED:
        return  # running the job twice must not write twice

    rubric = await session.get(Rubric, example.rubric_id)
    example.status = ExampleCVStatus.RUNNING
    example.error = None
    await session.commit()

    try:
        cv_text = await write_cv(rubric.content)
        result = await graph.ainvoke({"rubric": rubric.content, "cv_text": cv_text})
    except Exception as exc:
        example.status = ExampleCVStatus.FAILED
        example.error = str(exc)[:2000]
        await session.commit()
        raise

    example.cv_text = cv_text
    example.scores = _in_rubric_order(rubric.content, result["scores"])
    example.overall_score = result["overall_score"]
    example.status = ExampleCVStatus.COMPLETED
    await session.commit()

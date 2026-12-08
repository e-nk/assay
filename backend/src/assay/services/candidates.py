import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from assay.db.models import Candidate, Role
from assay.services.exceptions import CandidateNotFound, RoleNotFound


async def _require_role(session: AsyncSession, role_id: uuid.UUID) -> None:
    if await session.get(Role, role_id) is None:
        raise RoleNotFound(f"Role {role_id} not found")


async def add_candidate(
    session: AsyncSession, role_id: uuid.UUID, name: str, email: str | None, cv_text: str
) -> Candidate:
    await _require_role(session, role_id)
    candidate = Candidate(role_id=role_id, name=name, email=email, cv_text=cv_text)
    session.add(candidate)
    await session.commit()
    return candidate


async def list_candidates(session: AsyncSession, role_id: uuid.UUID) -> list[Candidate]:
    await _require_role(session, role_id)
    result = await session.scalars(
        select(Candidate).where(Candidate.role_id == role_id).order_by(Candidate.created_at)
    )
    return list(result)


async def get_candidate(
    session: AsyncSession, role_id: uuid.UUID, candidate_id: uuid.UUID
) -> Candidate:
    candidate = await session.scalar(
        select(Candidate).where(Candidate.id == candidate_id, Candidate.role_id == role_id)
    )
    if candidate is None:
        raise CandidateNotFound(f"Candidate {candidate_id} not found for role {role_id}")
    return candidate

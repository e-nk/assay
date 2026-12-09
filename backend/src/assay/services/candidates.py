import uuid
from typing import Any, NamedTuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from assay.db.models import Candidate, Interview, Report, Role, Screening
from assay.services.exceptions import CandidateNotFound, RoleNotFound


class CandidateActivity(NamedTuple):
    candidate: Candidate
    screening: Screening | None
    interview: Interview | None
    report: Report | None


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


async def _latest_per_candidate(
    session: AsyncSession,
    model: type[Screening] | type[Interview] | type[Report],
    role_id: uuid.UUID,
) -> dict[uuid.UUID, Any]:
    """The newest row of `model` for each candidate in the role, in one query."""
    ranked = (
        select(
            model.id,
            func.row_number()
            .over(partition_by=model.candidate_id, order_by=model.created_at.desc())
            .label("rank"),
        )
        .join(Candidate, Candidate.id == model.candidate_id)
        .where(Candidate.role_id == role_id)
        .subquery()
    )
    rows = await session.scalars(
        select(model).join(ranked, ranked.c.id == model.id).where(ranked.c.rank == 1)
    )
    return {row.candidate_id: row for row in rows}


async def list_candidates_with_activity(
    session: AsyncSession, role_id: uuid.UUID
) -> list[CandidateActivity]:
    candidates = await list_candidates(session, role_id)
    screenings = await _latest_per_candidate(session, Screening, role_id)
    interviews = await _latest_per_candidate(session, Interview, role_id)
    reports = await _latest_per_candidate(session, Report, role_id)
    return [
        CandidateActivity(c, screenings.get(c.id), interviews.get(c.id), reports.get(c.id))
        for c in candidates
    ]


async def get_candidate(
    session: AsyncSession, role_id: uuid.UUID, candidate_id: uuid.UUID
) -> Candidate:
    candidate = await session.scalar(
        select(Candidate).where(Candidate.id == candidate_id, Candidate.role_id == role_id)
    )
    if candidate is None:
        raise CandidateNotFound(f"Candidate {candidate_id} not found for role {role_id}")
    return candidate

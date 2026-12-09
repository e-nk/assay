import uuid
from typing import Any

from langgraph.graph.state import CompiledStateGraph
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from assay.agents.screener.graph import recommend
from assay.core.config import get_settings
from assay.db.models import (
    Candidate,
    CandidateStatus,
    Recommendation,
    Role,
    Rubric,
    RubricStatus,
    Screening,
    ScreeningScore,
    ScreeningStatus,
)
from assay.services.candidates import get_candidate
from assay.services.exceptions import (
    NoApprovedRubric,
    RoleNotFound,
    ScoreNotFound,
    ScreeningInProgress,
    ScreeningNotFound,
)
from assay.worker.app import app as worker_app

SCREEN_TASK = "screen_candidate"
DONE = (ScreeningStatus.COMPLETED, ScreeningStatus.INCOMPLETE)


# --- Reading -------------------------------------------------------------------


async def approved_rubric(session: AsyncSession, role_id: uuid.UUID) -> Rubric:
    if await session.get(Role, role_id) is None:
        raise RoleNotFound(f"Role {role_id} not found")
    rubric = await session.scalar(
        select(Rubric)
        .where(Rubric.role_id == role_id, Rubric.status == RubricStatus.APPROVED)
        .order_by(Rubric.version.desc())
        .limit(1)
    )
    if rubric is None:
        raise NoApprovedRubric(f"Role {role_id} has no approved rubric yet.")
    return rubric


async def get_screening(
    session: AsyncSession, role_id: uuid.UUID, candidate_id: uuid.UUID, screening_id: uuid.UUID
) -> Screening:
    screening = await session.scalar(
        select(Screening)
        .join(Screening.candidate)
        .where(
            Screening.id == screening_id,
            Screening.candidate_id == candidate_id,
            Candidate.role_id == role_id,
        )
        .options(selectinload(Screening.scores))
    )
    if screening is None:
        raise ScreeningNotFound(f"Screening {screening_id} not found")
    return screening


async def list_screenings(
    session: AsyncSession, role_id: uuid.UUID, candidate_id: uuid.UUID
) -> list[Screening]:
    await get_candidate(session, role_id, candidate_id)
    result = await session.scalars(
        select(Screening)
        .where(Screening.candidate_id == candidate_id)
        .order_by(Screening.created_at)
        .options(selectinload(Screening.scores))
    )
    return list(result)


# --- Queueing (API side) -------------------------------------------------------


async def _queue(session: AsyncSession, candidate: Candidate, rubric: Rubric) -> Screening:
    screening = Screening(
        candidate_id=candidate.id, rubric_id=rubric.id, model=get_settings().agent_model
    )
    candidate.status = CandidateStatus.SCREENING
    session.add(screening)
    await session.commit()

    try:
        await worker_app.configure_task(name=SCREEN_TASK).defer_async(
            screening_id=str(screening.id)
        )
    except Exception as exc:
        screening.status = ScreeningStatus.FAILED
        screening.error = f"Could not queue job: {exc}"[:2000]
        candidate.status = CandidateStatus.SCREENING_FAILED
        await session.commit()
        raise
    return screening


async def queue_screening(
    session: AsyncSession, role_id: uuid.UUID, candidate_id: uuid.UUID
) -> Screening:
    candidate = await get_candidate(session, role_id, candidate_id)
    if candidate.status == CandidateStatus.SCREENING:
        raise ScreeningInProgress(f"Candidate {candidate_id} is already being screened.")
    rubric = await approved_rubric(session, role_id)
    return await _queue(session, candidate, rubric)


async def queue_role_screenings(session: AsyncSession, role_id: uuid.UUID) -> list[Screening]:
    rubric = await approved_rubric(session, role_id)
    candidates = list(
        await session.scalars(
            select(Candidate)
            .where(
                Candidate.role_id == role_id,
                Candidate.status.in_([CandidateStatus.NEW, CandidateStatus.SCREENING_FAILED]),
            )
            .order_by(Candidate.created_at)
        )
    )
    return [await _queue(session, c, rubric) for c in candidates]


# --- Running (worker side) -----------------------------------------------------


async def run_screening(
    session: AsyncSession, graph: CompiledStateGraph, screening_id: uuid.UUID
) -> None:
    screening = await session.scalar(
        select(Screening)
        .where(Screening.id == screening_id)
        .options(selectinload(Screening.candidate))
    )
    if screening is None:
        raise ScreeningNotFound(f"Screening {screening_id} not found")
    if screening.status in DONE:
        return  # already finished: running the job twice must not score twice

    candidate = screening.candidate
    rubric = await session.get(Rubric, screening.rubric_id)
    screening.status = ScreeningStatus.RUNNING
    screening.error = None
    candidate.status = CandidateStatus.SCREENING
    await session.commit()

    try:
        result = await graph.ainvoke({"rubric": rubric.content, "cv_text": candidate.cv_text})
    except Exception as exc:
        screening.status = ScreeningStatus.FAILED
        screening.error = str(exc)[:2000]
        candidate.status = CandidateStatus.SCREENING_FAILED
        await session.commit()
        raise

    session.add_all(
        ScreeningScore(
            screening_id=screening.id,
            criterion_id=s["criterion_id"],
            score=s["score"],
            evidence=s["evidence"],
            reasoning=s["reasoning"],
            attempts=s["attempts"],
            error=s.get("error"),
        )
        for s in result["scores"]
    )
    if result["failed_criteria"]:
        screening.status = ScreeningStatus.INCOMPLETE
    else:
        screening.status = ScreeningStatus.COMPLETED
        screening.overall_score = result["overall_score"]
        screening.recommendation = Recommendation(result["recommendation"])
    candidate.status = CandidateStatus.SCREENED
    await session.commit()


# --- Reviewer overrides --------------------------------------------------------


def _recompute(screening: Screening, rubric_content: dict[str, Any]) -> None:
    """Weighted score from effective scores: reviewer_score first, then the agent's score.

    Same rule, and same raw-dict reading, as agents.report.combine. Any criterion with
    no score at all leaves overall_score and recommendation as they are. Row-level scores
    are never changed, so the agent's original total can always be rebuilt from them.
    """
    effective = {
        s.criterion_id: s.reviewer_score if s.reviewer_score is not None else s.score
        for s in screening.scores
    }
    criteria = rubric_content["criteria"]
    values = [effective.get(c["id"]) for c in criteria]
    if any(v is None for v in values):
        return
    overall = round(sum(c["weight"] * v for c, v in zip(criteria, values, strict=True)), 2)
    screening.overall_score = overall
    screening.recommendation = Recommendation(recommend(overall))


async def override_score(
    session: AsyncSession,
    role_id: uuid.UUID,
    candidate_id: uuid.UUID,
    screening_id: uuid.UUID,
    criterion_id: str,
    score: int,
    note: str,
    reviewer_email: str,
) -> ScreeningScore:
    screening = await get_screening(session, role_id, candidate_id, screening_id)
    row = next((s for s in screening.scores if s.criterion_id == criterion_id), None)
    if row is None:
        raise ScoreNotFound(f"No score for {criterion_id} in screening {screening_id}")
    row.reviewer_score = score
    row.reviewer_note = note
    row.reviewed_by = reviewer_email

    rubric = await session.get(Rubric, screening.rubric_id)
    _recompute(screening, rubric.content)
    await session.commit()
    return row

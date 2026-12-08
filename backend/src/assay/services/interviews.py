import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from langgraph.graph.state import CompiledStateGraph
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from assay.db.models import (
    Candidate,
    Interview,
    InterviewStatus,
    Rubric,
    Screening,
    ScreeningScore,
    ScreeningStatus,
)
from assay.services.candidates import get_candidate
from assay.services.exceptions import InterviewClosed, InterviewNotFound, InvalidInvite
from assay.services.screenings import approved_rubric

INVITE_LIFETIME = timedelta(days=7)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def thread(interview_id: uuid.UUID) -> dict[str, Any]:
    return {"configurable": {"thread_id": f"interview-{interview_id}"}}


# --- Reviewer side ---------------------------------------------------------------


async def _latest_screening(
    session: AsyncSession, candidate_id: uuid.UUID, rubric_id: uuid.UUID
) -> Screening | None:
    return await session.scalar(
        select(Screening)
        .where(
            Screening.candidate_id == candidate_id,
            Screening.rubric_id == rubric_id,
            Screening.status.in_([ScreeningStatus.COMPLETED, ScreeningStatus.INCOMPLETE]),
        )
        .order_by(Screening.created_at.desc())
        .limit(1)
    )


async def create_interview(
    session: AsyncSession, role_id: uuid.UUID, candidate_id: uuid.UUID
) -> tuple[Interview, str]:
    """Create an invite. Returns the interview and the raw token, which is never stored."""
    candidate = await get_candidate(session, role_id, candidate_id)
    rubric = await approved_rubric(session, role_id)
    screening = await _latest_screening(session, candidate.id, rubric.id)

    token = secrets.token_urlsafe(32)
    interview = Interview(
        candidate_id=candidate.id,
        rubric_id=rubric.id,
        screening_id=screening.id if screening else None,
        token_hash=hash_token(token),
        expires_at=datetime.now(UTC) + INVITE_LIFETIME,
    )
    session.add(interview)
    await session.commit()
    return interview, token


async def get_interview(
    session: AsyncSession, role_id: uuid.UUID, candidate_id: uuid.UUID, interview_id: uuid.UUID
) -> Interview:
    interview = await session.scalar(
        select(Interview)
        .join(Candidate, Candidate.id == Interview.candidate_id)
        .where(
            Interview.id == interview_id,
            Interview.candidate_id == candidate_id,
            Candidate.role_id == role_id,
        )
    )
    if interview is None:
        raise InterviewNotFound(f"Interview {interview_id} not found")
    return interview


# --- Candidate side ---------------------------------------------------------------


async def interview_for_token(session: AsyncSession, token: str) -> Interview:
    interview = await session.scalar(
        select(Interview).where(Interview.token_hash == hash_token(token))
    )
    if interview is None or interview.expires_at < datetime.now(UTC):
        raise InvalidInvite("This invite link is invalid or has expired.")
    return interview


async def pending_question(
    graph: CompiledStateGraph, interview: Interview
) -> dict[str, Any] | None:
    snapshot = await graph.aget_state(thread(interview.id))
    return snapshot.interrupts[0].value if snapshot.interrupts else None


async def _screening_scores(
    session: AsyncSession, screening_id: uuid.UUID | None
) -> dict[str, int | None]:
    if screening_id is None:
        return {}
    rows = await session.scalars(
        select(ScreeningScore).where(ScreeningScore.screening_id == screening_id)
    )
    return {row.criterion_id: row.score for row in rows}


async def start_interview(
    session: AsyncSession, graph: CompiledStateGraph, interview: Interview
) -> dict[str, Any] | None:
    """Start the interview if needed, and return the question waiting for an answer."""
    if interview.status == InterviewStatus.INVITED:
        rubric = await session.get(Rubric, interview.rubric_id)
        scores = await _screening_scores(session, interview.screening_id)
        interview.status = InterviewStatus.IN_PROGRESS
        interview.started_at = datetime.now(UTC)
        await session.commit()
        try:
            await graph.ainvoke(
                {"rubric": rubric.content, "screening_scores": scores}, thread(interview.id)
            )
        except Exception:
            interview.status = InterviewStatus.FAILED
            await session.commit()
            raise
    elif interview.status != InterviewStatus.IN_PROGRESS:
        raise InterviewClosed(f"This interview is {interview.status}.")

    return await pending_question(graph, interview)

import hashlib
import logging
import secrets
import uuid
from collections.abc import AsyncIterator, Callable
from contextlib import AbstractAsyncContextManager
from datetime import UTC, datetime, timedelta
from typing import Any

from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command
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
from assay.services.exceptions import (
    InterviewClosed,
    InterviewNotFound,
    InvalidInvite,
    NoPendingQuestion,
)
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


async def list_interviews(
    session: AsyncSession, role_id: uuid.UUID, candidate_id: uuid.UUID
) -> list[Interview]:
    """Every interview for the candidate, newest first. 404 if the candidate is not in the role."""
    await get_candidate(session, role_id, candidate_id)
    rows = await session.scalars(
        select(Interview)
        .where(Interview.candidate_id == candidate_id)
        .order_by(Interview.created_at.desc())
    )
    return list(rows)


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


logger = logging.getLogger(__name__)

SessionFactory = Callable[[], AbstractAsyncContextManager[AsyncSession]]

PROGRESS_LABELS = {
    "ask": "Answer received",
    "assess": "Answer reviewed",
    "choose_question": "Next question chosen",
    "finish": "Interview finished",
}


async def check_answerable(
    graph: CompiledStateGraph, interview: Interview, question_number: int
) -> None:
    """Refuse an answer before streaming starts, while we can still send a 409."""
    if interview.status == InterviewStatus.INVITED:
        raise NoPendingQuestion("Start the interview first.")
    if interview.status != InterviewStatus.IN_PROGRESS:
        raise InterviewClosed(f"This interview is {interview.status}.")
    pending = await pending_question(graph, interview)
    if pending is None:
        raise NoPendingQuestion("There is no question waiting for an answer.")
    if pending["number"] != question_number:
        raise NoPendingQuestion("This question was already answered.")


async def _complete(session: AsyncSession, interview_id: uuid.UUID, values: dict) -> None:
    interview = await session.get(Interview, interview_id)
    interview.turns = values.get("turns", [])
    interview.summary = values.get("summary")
    interview.status = InterviewStatus.COMPLETED
    interview.completed_at = datetime.now(UTC)
    await session.commit()


async def _fail(session: AsyncSession, interview_id: uuid.UUID) -> None:
    interview = await session.get(Interview, interview_id)
    interview.status = InterviewStatus.FAILED
    await session.commit()


async def answer_events(
    session_factory: SessionFactory,
    graph: CompiledStateGraph,
    interview_id: uuid.UUID,
    answer: str,
) -> AsyncIterator[dict[str, Any]]:
    """Resume the interview with an answer, yielding events as the graph moves."""
    config = thread(interview_id)
    try:
        async for chunk in graph.astream(Command(resume=answer), config, stream_mode="updates"):
            for node, update in chunk.items():
                if node == "__interrupt__":
                    yield {"event": "question", "data": update[0].value}
                elif node in PROGRESS_LABELS:
                    yield {"event": "progress", "data": {"step": PROGRESS_LABELS[node]}}

        snapshot = await graph.aget_state(config)
        if not snapshot.next:
            async with session_factory() as session:
                await _complete(session, interview_id, snapshot.values)
            yield {
                "event": "completed",
                "data": {"message": "Thank you. Your interview is complete."},
            }
    except Exception:
        logger.exception("Interview %s failed while answering", interview_id)
        async with session_factory() as session:
            await _fail(session, interview_id)
        yield {
            "event": "error",
            "data": {"message": "Something went wrong. Please contact the team."},
        }

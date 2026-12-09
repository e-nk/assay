import uuid
from typing import Any

from fastapi import APIRouter, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from assay.api.deps import (
    InterviewGraphDep,
    InvitedInterviewDep,
    SessionDep,
    SessionFactoryDep,
)
from assay.api.schemas.interviews import (
    AnswerRequest,
    CandidateInterviewView,
    InterviewInvite,
    InterviewRead,
)
from assay.api.sse import sse
from assay.db.models import Candidate, Interview, InterviewStatus, Role
from assay.services import interviews as interviews_service

reviewer_router = APIRouter(
    prefix="/roles/{role_id}/candidates/{candidate_id}/interviews", tags=["interviews"]
)
candidate_router = APIRouter(prefix="/candidate/interview", tags=["candidate"])


# --- Reviewer ----------------------------------------------------------------------


@reviewer_router.get("", response_model=list[InterviewRead])
async def list_interviews(
    role_id: uuid.UUID, candidate_id: uuid.UUID, session: SessionDep
) -> list[Interview]:
    return await interviews_service.list_interviews(session, role_id, candidate_id)


@reviewer_router.post("", response_model=InterviewInvite, status_code=status.HTTP_201_CREATED)
async def create_invite(
    role_id: uuid.UUID, candidate_id: uuid.UUID, session: SessionDep
) -> InterviewInvite:
    interview, token = await interviews_service.create_interview(session, role_id, candidate_id)
    return InterviewInvite(
        id=interview.id,
        status=interview.status,
        expires_at=interview.expires_at,
        invite_token=token,
    )


@reviewer_router.get("/{interview_id}", response_model=InterviewRead)
async def read_interview(
    role_id: uuid.UUID, candidate_id: uuid.UUID, interview_id: uuid.UUID, session: SessionDep
) -> Interview:
    return await interviews_service.get_interview(session, role_id, candidate_id, interview_id)


# --- Candidate: authenticated by invite token -----------------------------------------


async def _view(
    session: AsyncSession, interview: Interview, question: dict[str, Any] | None
) -> CandidateInterviewView:
    candidate = await session.get(Candidate, interview.candidate_id)
    role = await session.get(Role, candidate.role_id)
    return CandidateInterviewView(
        status=interview.status,
        role_title=role.title,
        candidate_name=candidate.name,
        question=question,
    )


@candidate_router.get("", response_model=CandidateInterviewView)
async def current_question(
    interview: InvitedInterviewDep, session: SessionDep, graph: InterviewGraphDep
) -> CandidateInterviewView:
    question = None
    if interview.status == InterviewStatus.IN_PROGRESS:
        question = await interviews_service.pending_question(graph, interview)
    return await _view(session, interview, question)


@candidate_router.post("/start", response_model=CandidateInterviewView)
async def start(
    interview: InvitedInterviewDep, session: SessionDep, graph: InterviewGraphDep
) -> CandidateInterviewView:
    question = await interviews_service.start_interview(session, graph, interview)
    return await _view(session, interview, question)


@candidate_router.post("/answer")
async def answer(
    body: AnswerRequest,
    interview: InvitedInterviewDep,
    graph: InterviewGraphDep,
    session_factory: SessionFactoryDep,
) -> StreamingResponse:
    await interviews_service.check_answerable(graph, interview, body.question_number)
    events = interviews_service.answer_events(session_factory, graph, interview.id, body.answer)
    return StreamingResponse(
        sse(events),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

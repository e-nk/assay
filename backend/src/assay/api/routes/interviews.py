import uuid

from fastapi import APIRouter, status

from assay.api.deps import InterviewGraphDep, InvitedInterviewDep, SessionDep
from assay.api.schemas.interviews import CandidateInterviewView, InterviewInvite, InterviewRead
from assay.db.models import Interview, InterviewStatus
from assay.services import interviews as interviews_service

reviewer_router = APIRouter(
    prefix="/roles/{role_id}/candidates/{candidate_id}/interviews", tags=["interviews"]
)
candidate_router = APIRouter(prefix="/candidate/interview", tags=["candidate"])


# --- Reviewer ----------------------------------------------------------------------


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


@candidate_router.get("", response_model=CandidateInterviewView)
async def current_question(
    interview: InvitedInterviewDep, graph: InterviewGraphDep
) -> CandidateInterviewView:
    question = None
    if interview.status == InterviewStatus.IN_PROGRESS:
        question = await interviews_service.pending_question(graph, interview)
    return CandidateInterviewView(status=interview.status, question=question)


@candidate_router.post("/start", response_model=CandidateInterviewView)
async def start(
    interview: InvitedInterviewDep, session: SessionDep, graph: InterviewGraphDep
) -> CandidateInterviewView:
    question = await interviews_service.start_interview(session, graph, interview)
    return CandidateInterviewView(status=interview.status, question=question)

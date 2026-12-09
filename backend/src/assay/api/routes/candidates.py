import uuid

from fastapi import APIRouter, status

from assay.api.deps import SessionDep
from assay.api.schemas.candidates import (
    CandidateCreate,
    CandidateRead,
    CandidateSummary,
    InterviewBrief,
    ReportBrief,
    ScreeningBrief,
)
from assay.db.models import Candidate
from assay.services import candidates as candidates_service
from assay.services.candidates import CandidateActivity

router = APIRouter(prefix="/roles/{role_id}/candidates", tags=["candidates"])


def _summary(row: CandidateActivity) -> CandidateSummary:
    c = row.candidate
    return CandidateSummary(
        id=c.id,
        name=c.name,
        email=c.email,
        status=c.status,
        created_at=c.created_at,
        latest_screening=ScreeningBrief.model_validate(row.screening) if row.screening else None,
        latest_interview=InterviewBrief.model_validate(row.interview) if row.interview else None,
        latest_report=ReportBrief.model_validate(row.report) if row.report else None,
    )


@router.post("", response_model=CandidateRead, status_code=status.HTTP_201_CREATED)
async def add_candidate(
    role_id: uuid.UUID, body: CandidateCreate, session: SessionDep
) -> Candidate:
    return await candidates_service.add_candidate(
        session, role_id, body.name, body.email, body.cv_text
    )


@router.get("", response_model=list[CandidateSummary])
async def list_candidates(role_id: uuid.UUID, session: SessionDep) -> list[CandidateSummary]:
    rows = await candidates_service.list_candidates_with_activity(session, role_id)
    return [_summary(row) for row in rows]


@router.get("/{candidate_id}", response_model=CandidateRead)
async def read_candidate(
    role_id: uuid.UUID, candidate_id: uuid.UUID, session: SessionDep
) -> Candidate:
    return await candidates_service.get_candidate(session, role_id, candidate_id)

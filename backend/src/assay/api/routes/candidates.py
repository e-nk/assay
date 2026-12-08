import uuid

from fastapi import APIRouter, status

from assay.api.deps import SessionDep
from assay.api.schemas.candidates import CandidateCreate, CandidateRead, CandidateSummary
from assay.db.models import Candidate
from assay.services import candidates as candidates_service

router = APIRouter(prefix="/roles/{role_id}/candidates", tags=["candidates"])


@router.post("", response_model=CandidateRead, status_code=status.HTTP_201_CREATED)
async def add_candidate(
    role_id: uuid.UUID, body: CandidateCreate, session: SessionDep
) -> Candidate:
    return await candidates_service.add_candidate(
        session, role_id, body.name, body.email, body.cv_text
    )


@router.get("", response_model=list[CandidateSummary])
async def list_candidates(role_id: uuid.UUID, session: SessionDep) -> list[Candidate]:
    return await candidates_service.list_candidates(session, role_id)


@router.get("/{candidate_id}", response_model=CandidateRead)
async def read_candidate(
    role_id: uuid.UUID, candidate_id: uuid.UUID, session: SessionDep
) -> Candidate:
    return await candidates_service.get_candidate(session, role_id, candidate_id)

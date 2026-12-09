import uuid

from fastapi import APIRouter, status

from assay.api.deps import ReviewerDep, SessionDep
from assay.api.schemas.screenings import (
    ScoreOverride,
    ScreeningQueued,
    ScreeningRead,
    ScreeningScoreRead,
)
from assay.db.models import Screening, ScreeningScore
from assay.services import screenings as screenings_service

router = APIRouter(
    prefix="/roles/{role_id}/candidates/{candidate_id}/screenings", tags=["screenings"]
)
role_router = APIRouter(prefix="/roles/{role_id}/screenings", tags=["screenings"])


@router.post("", response_model=ScreeningQueued, status_code=status.HTTP_202_ACCEPTED)
async def queue_screening(
    role_id: uuid.UUID, candidate_id: uuid.UUID, session: SessionDep
) -> Screening:
    return await screenings_service.queue_screening(session, role_id, candidate_id)


@router.get("", response_model=list[ScreeningRead])
async def list_screenings(
    role_id: uuid.UUID, candidate_id: uuid.UUID, session: SessionDep
) -> list[Screening]:
    return await screenings_service.list_screenings(session, role_id, candidate_id)


@router.get("/{screening_id}", response_model=ScreeningRead)
async def read_screening(
    role_id: uuid.UUID, candidate_id: uuid.UUID, screening_id: uuid.UUID, session: SessionDep
) -> Screening:
    return await screenings_service.get_screening(session, role_id, candidate_id, screening_id)


@role_router.post("", response_model=list[ScreeningQueued], status_code=status.HTTP_202_ACCEPTED)
async def queue_role_screenings(role_id: uuid.UUID, session: SessionDep) -> list[Screening]:
    return await screenings_service.queue_role_screenings(session, role_id)


@router.patch("/{screening_id}/scores/{criterion_id}", response_model=ScreeningScoreRead)
async def override_score(
    role_id: uuid.UUID,
    candidate_id: uuid.UUID,
    screening_id: uuid.UUID,
    criterion_id: str,
    body: ScoreOverride,
    session: SessionDep,
    reviewer: ReviewerDep,
) -> ScreeningScore:
    return await screenings_service.override_score(
        session,
        role_id,
        candidate_id,
        screening_id,
        criterion_id,
        body.score,
        body.note,
        reviewer.email,
    )

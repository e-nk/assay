import uuid

from fastapi import APIRouter, status

from assay.api.deps import ScreeningGraphDep, SessionDep
from assay.api.schemas.screenings import ScreeningRead
from assay.db.models import Screening
from assay.services import screenings as screenings_service

router = APIRouter(
    prefix="/roles/{role_id}/candidates/{candidate_id}/screenings", tags=["screenings"]
)


@router.post("", response_model=ScreeningRead, status_code=status.HTTP_201_CREATED)
async def screen_candidate(
    role_id: uuid.UUID, candidate_id: uuid.UUID, session: SessionDep, graph: ScreeningGraphDep
) -> Screening:
    return await screenings_service.screen_candidate(session, graph, role_id, candidate_id)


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

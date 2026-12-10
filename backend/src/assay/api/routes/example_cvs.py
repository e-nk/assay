import uuid

from fastapi import APIRouter, status

from assay.api.deps import SessionDep
from assay.api.schemas.example_cvs import ExampleCVRead
from assay.db.models import ExampleCV
from assay.services import example_cvs as example_cvs_service

router = APIRouter(prefix="/roles/{role_id}/example-cv", tags=["example-cv"])


@router.post("", response_model=ExampleCVRead, status_code=status.HTTP_202_ACCEPTED)
async def create_example(role_id: uuid.UUID, session: SessionDep) -> ExampleCV:
    return await example_cvs_service.queue_example(session, role_id)


@router.get("", response_model=ExampleCVRead)
async def read_example(role_id: uuid.UUID, session: SessionDep) -> ExampleCV:
    return await example_cvs_service.latest_example(session, role_id)

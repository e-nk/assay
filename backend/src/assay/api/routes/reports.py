import uuid

from fastapi import APIRouter, status

from assay.api.deps import ReviewerDep, SessionDep
from assay.api.schemas.reports import DecisionRequest, ReportRead
from assay.db.models import Report
from assay.services import reports as reports_service

router = APIRouter(prefix="/roles/{role_id}/candidates/{candidate_id}/reports", tags=["reports"])


@router.post("", response_model=ReportRead, status_code=status.HTTP_201_CREATED)
async def create_report(role_id: uuid.UUID, candidate_id: uuid.UUID, session: SessionDep) -> Report:
    return await reports_service.create_report(session, role_id, candidate_id)


@router.get("", response_model=list[ReportRead])
async def list_reports(
    role_id: uuid.UUID, candidate_id: uuid.UUID, session: SessionDep
) -> list[Report]:
    return await reports_service.list_reports(session, role_id, candidate_id)


@router.get("/{report_id}", response_model=ReportRead)
async def read_report(
    role_id: uuid.UUID, candidate_id: uuid.UUID, report_id: uuid.UUID, session: SessionDep
) -> Report:
    return await reports_service.get_report(session, role_id, candidate_id, report_id)


@router.post("/{report_id}/decision", response_model=ReportRead)
async def decide(
    role_id: uuid.UUID,
    candidate_id: uuid.UUID,
    report_id: uuid.UUID,
    body: DecisionRequest,
    session: SessionDep,
    reviewer: ReviewerDep,
) -> Report:
    return await reports_service.decide(
        session, role_id, candidate_id, report_id, body.decision, body.note, reviewer.email
    )

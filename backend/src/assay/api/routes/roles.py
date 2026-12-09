import uuid

from fastapi import APIRouter, status

from assay.api.deps import RubricGraphDep, SessionDep
from assay.api.schemas.roles import RevisionRequest, RoleCreate, RoleRead, RoleSummary
from assay.db.models import Role
from assay.services import roles as roles_service

router = APIRouter(prefix="/roles", tags=["roles"])


@router.post("", response_model=RoleRead, status_code=status.HTTP_201_CREATED)
async def create_role(body: RoleCreate, session: SessionDep, graph: RubricGraphDep) -> Role:
    return await roles_service.create_role(session, graph, body.title, body.spec)


@router.get("/{role_id}", response_model=RoleRead)
async def read_role(role_id: uuid.UUID, session: SessionDep) -> Role:
    return await roles_service.get_role(session, role_id)


@router.post("/{role_id}/rubric/approve", response_model=RoleRead)
async def approve_rubric(role_id: uuid.UUID, session: SessionDep, graph: RubricGraphDep) -> Role:
    return await roles_service.approve_rubric(session, graph, role_id)


@router.post("/{role_id}/rubric/revise", response_model=RoleRead)
async def revise_rubric(
    role_id: uuid.UUID, body: RevisionRequest, session: SessionDep, graph: RubricGraphDep
) -> Role:
    return await roles_service.revise_rubric(session, graph, role_id, body.feedback)


@router.get("", response_model=list[RoleSummary])
async def list_roles(session: SessionDep) -> list[RoleSummary]:
    rows = await roles_service.list_roles(session)
    return [
        RoleSummary(
            id=row.role.id,
            title=row.role.title,
            status=row.role.status,
            created_at=row.role.created_at,
            rubric_version=row.rubric_version,
            candidate_count=row.candidate_count,
            screened_count=row.screened_count,
        )
        for row in rows
    ]

from fastapi import APIRouter, Depends

from assay.api.deps import get_reviewer
from assay.api.routes import (
    candidates,
    example_cvs,
    health,
    interviews,
    reports,
    roles,
    screenings,
)

reviewer_only = [Depends(get_reviewer)]

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(interviews.candidate_router)

for router in (
    roles.router,
    candidates.router,
    screenings.router,
    screenings.role_router,
    interviews.reviewer_router,
    reports.router,
    example_cvs.router,
):
    api_router.include_router(router, dependencies=reviewer_only)

from fastapi import APIRouter

from assay.api.routes import candidates, health, interviews, reports, roles, screenings

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(roles.router)
api_router.include_router(candidates.router)
api_router.include_router(screenings.router)
api_router.include_router(screenings.role_router)
api_router.include_router(interviews.reviewer_router)
api_router.include_router(interviews.candidate_router)
api_router.include_router(reports.router)

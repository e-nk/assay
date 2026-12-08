from fastapi import APIRouter

from assay.api.routes import health, roles

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(roles.router)

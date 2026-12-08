from fastapi import APIRouter

from assay.api.routes import health

api_router = APIRouter()
api_router.include_router(health.router)

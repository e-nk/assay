from fastapi import FastAPI

from assay.api.router import api_router
from assay.core.config import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, debug=settings.debug)
    app.include_router(api_router, prefix="/api")
    return app


app = create_app()

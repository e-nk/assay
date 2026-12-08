from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from assay.agents.rubric.graph import build_rubric_graph
from assay.agents.screener.graph import build_screening_graph
from assay.api.errors import register_exception_handlers
from assay.api.router import api_router
from assay.core.config import get_settings
from assay.db.session import engine


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    async with AsyncPostgresSaver.from_conn_string(
        settings.checkpoint_database_url
    ) as checkpointer:
        await checkpointer.setup()
        app.state.rubric_graph = build_rubric_graph(checkpointer=checkpointer)
        app.state.screening_graph = build_screening_graph()
        yield
    await engine.dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, debug=settings.debug, lifespan=lifespan)
    app.include_router(api_router, prefix="/api")
    register_exception_handlers(app)
    return app


app = create_app()

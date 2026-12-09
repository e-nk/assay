from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from assay.agents.interviewer.graph import build_interview_graph
from assay.agents.interviewer.tools import pick_question
from assay.agents.rubric.graph import build_rubric_graph
from assay.api.errors import register_exception_handlers
from assay.api.router import api_router
from assay.core.config import get_settings
from assay.db.session import engine
from assay.worker.app import app as worker_app


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    async with (
        AsyncPostgresSaver.from_conn_string(settings.psycopg_database_url) as checkpointer,
        worker_app.open_async(),
    ):
        await checkpointer.setup()
        app.state.rubric_graph = build_rubric_graph(checkpointer=checkpointer)
        app.state.interview_graph = build_interview_graph(pick_question, checkpointer=checkpointer)
        yield
    await engine.dispose()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name, debug=settings.debug, lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PATCH"],
        allow_headers=["Authorization", "Content-Type"],
    )
    app.include_router(api_router, prefix="/api")
    register_exception_handlers(app)
    return app


app = create_app()

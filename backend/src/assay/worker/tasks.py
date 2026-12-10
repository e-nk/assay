import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from procrastinate import RetryStrategy
from sqlalchemy.ext.asyncio import AsyncSession

from assay.agents.screener.graph import build_screening_graph
from assay.db.session import SessionLocal
from assay.services.example_cvs import run_example
from assay.services.screenings import run_screening
from assay.worker.app import app

screening_graph = build_screening_graph()


@asynccontextmanager
async def open_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session


@app.task(name="screen_candidate", retry=RetryStrategy(max_attempts=3, wait=30))
async def screen_candidate(screening_id: str) -> None:
    async with open_session() as session:
        await run_screening(session, screening_graph, uuid.UUID(screening_id))


@app.task(name="generate_example_cv", retry=RetryStrategy(max_attempts=3, wait=30))
async def generate_example_cv(example_id: str) -> None:
    async with open_session() as session:
        await run_example(session, screening_graph, uuid.UUID(example_id))

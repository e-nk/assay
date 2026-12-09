import copy
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from langgraph.checkpoint.memory import InMemorySaver
from procrastinate import testing
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from assay.agents.rubric import graph as rubric_graph
from assay.api.deps import Reviewer, get_reviewer, get_rubric_graph, get_session_factory
from assay.core.config import get_settings
from assay.db.session import get_session
from assay.main import create_app
from assay.worker.app import app as worker_app

settings = get_settings()
if settings.test_database_url is None:
    raise RuntimeError("TEST_DATABASE_URL must be set to run tests")
TEST_DATABASE_URL = str(settings.test_database_url)


# --- Database -----------------------------------------------------------------


@pytest.fixture(scope="session", autouse=True)
def migrated_test_db() -> None:
    """Rebuild the test database schema once per test run."""
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", TEST_DATABASE_URL.replace("%", "%%"))
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")


@pytest.fixture
async def engine() -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_session(engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """A session inside a transaction that is always rolled back."""
    async with engine.connect() as conn:
        transaction = await conn.begin()
        session = AsyncSession(
            bind=conn,
            expire_on_commit=False,
            join_transaction_mode="create_savepoint",
        )
        try:
            yield session
        finally:
            await session.close()
            await transaction.rollback()


# --- App and HTTP client --------------------------------------------------------


@pytest.fixture
def app(db_session: AsyncSession) -> FastAPI:
    app = create_app()

    async def override_get_session() -> AsyncIterator[AsyncSession]:
        yield db_session

    @asynccontextmanager
    async def test_session_factory() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_session] = override_get_session
    app.dependency_overrides[get_session_factory] = lambda: test_session_factory
    app.dependency_overrides[get_reviewer] = lambda: Reviewer(email="reviewer@test.dev")
    return app


@pytest.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


# --- Agents ---------------------------------------------------------------------

# The smallest rubric that passes assay.agents.rubric.schemas.Rubric:
# three criteria, unique ids, weights summing to 1, one strong_evidence line each.
FAKE_RUBRIC: dict[str, Any] = {
    "role_title": "Backend Engineer",
    "seniority": "senior",
    "summary": "APIs and databases.",
    "criteria": [
        {
            "id": "python_apis",
            "name": "Python APIs",
            "description": "Builds and ships typed Python web APIs.",
            "weight": 0.4,
            "strong_evidence": ["Shipped a FastAPI or Django service to production"],
            "weak_signals": ["Lists Python without a project"],
        },
        {
            "id": "postgres_integrity",
            "name": "Postgres integrity",
            "description": "Keeps data correct with constraints and transactions.",
            "weight": 0.35,
            "strong_evidence": ["Chose an isolation level for a concrete anomaly"],
            "weak_signals": [],
        },
        {
            "id": "production_ownership",
            "name": "Production ownership",
            "description": "Runs what they build: on-call, incidents, observability.",
            "weight": 0.25,
            "strong_evidence": ["Was on call with runbooks and alerts"],
            "weak_signals": [],
        },
    ],
}


@pytest.fixture
def valid_rubric() -> dict[str, Any]:
    """A fresh copy of FAKE_RUBRIC, safe for a test to mutate."""
    return copy.deepcopy(FAKE_RUBRIC)


@pytest.fixture
def fake_rubric_graph(monkeypatch: pytest.MonkeyPatch, app: FastAPI):
    """A real rubric graph whose draft node returns a fixed rubric. No model calls."""

    def fake_draft(state):
        return {"rubric": copy.deepcopy(FAKE_RUBRIC), "draft_ok": True, "attempts": 1}

    monkeypatch.setattr(rubric_graph, "draft", fake_draft)
    graph = rubric_graph.build_rubric_graph(checkpointer=InMemorySaver())
    app.dependency_overrides[get_rubric_graph] = lambda: graph
    return graph


@pytest.fixture(autouse=True)
def in_memory_jobs():
    """Swap the real Postgres queue for an in-memory one in every test."""
    connector = testing.InMemoryConnector()
    with worker_app.replace_connector(connector):
        yield connector

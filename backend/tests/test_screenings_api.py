from contextlib import asynccontextmanager

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from assay.agents.screener import graph as screener_graph
from assay.db.models import (
    Candidate,
    CandidateStatus,
    Recommendation,
    Role,
    RoleStatus,
    Rubric,
    RubricStatus,
    Screening,
    ScreeningStatus,
)
from assay.services.screenings import run_screening
from assay.worker import tasks

RUBRIC_CONTENT = {
    "role_title": "Backend Engineer",
    "criteria": [
        {"id": "python_apis", "weight": 0.5},
        {"id": "databases", "weight": 0.3},
        {"id": "production", "weight": 0.2},
    ],
}
CV = "Built APIs. " * 30


@pytest.fixture
async def setup(db_session: AsyncSession) -> tuple[Role, Rubric, Candidate]:
    role = Role(title="Backend Engineer", spec="A role. " * 10, status=RoleStatus.RUBRIC_APPROVED)
    rubric = Rubric(role=role, version=1, content=RUBRIC_CONTENT, status=RubricStatus.APPROVED)
    candidate = Candidate(role=role, name="Amina Otieno", cv_text=CV)
    db_session.add_all([role, rubric, candidate])
    await db_session.commit()
    return role, rubric, candidate


@pytest.fixture
def fake_scores(monkeypatch: pytest.MonkeyPatch) -> dict:
    scores: dict = {"python_apis": 5, "databases": 4, "production": 2}

    async def fake_score(task):
        cid = task["criterion"]["id"]
        value = scores[cid]
        if value == "crash":
            raise RuntimeError("model API is down")
        return {
            "scores": [
                {
                    "criterion_id": cid,
                    "score": value,
                    "evidence": ["Built APIs."] if value else [],
                    "reasoning": "fake",
                    "attempts": 1,
                    "error": None if value else "gave up after 3 attempts",
                }
            ]
        }

    monkeypatch.setattr(screener_graph, "score_criterion", fake_score)
    return scores


@pytest.fixture
def graph(fake_scores):
    return screener_graph.build_screening_graph()


def url(role, candidate) -> str:
    return f"/api/roles/{role.id}/candidates/{candidate.id}/screenings"


async def queued_screening(db_session, rubric, candidate) -> Screening:
    screening = Screening(candidate_id=candidate.id, rubric_id=rubric.id, model="test-model")
    db_session.add(screening)
    await db_session.commit()
    return screening


async def with_scores(db_session, screening_id) -> Screening:
    return await db_session.scalar(
        select(Screening)
        .where(Screening.id == screening_id)
        .options(selectinload(Screening.scores))
    )


# --- API: queueing ---------------------------------------------------------------


async def test_queue_returns_202_and_defers_a_job(client, setup, in_memory_jobs):
    role, _, candidate = setup

    response = await client.post(url(role, candidate))
    body = response.json()

    assert response.status_code == 202, response.text
    assert body["status"] == "queued"
    jobs = list(in_memory_jobs.jobs.values())
    assert [(j["task_name"], j["args"]) for j in jobs] == [
        ("screen_candidate", {"screening_id": body["id"]})
    ]


async def test_cannot_queue_while_screening(client, setup):
    role, _, candidate = setup
    await client.post(url(role, candidate))

    response = await client.post(url(role, candidate))

    assert response.status_code == 409


async def test_no_approved_rubric_is_a_conflict(client, db_session):
    role = Role(title="Backend Engineer", spec="A role. " * 10)
    candidate = Candidate(role=role, name="Amina Otieno", cv_text=CV)
    db_session.add_all([role, candidate])
    await db_session.commit()

    response = await client.post(url(role, candidate))

    assert response.status_code == 409


async def test_batch_queues_only_unscreened_candidates(client, setup, db_session, in_memory_jobs):
    role, _, amina = setup
    db_session.add_all(
        [
            Candidate(role_id=role.id, name="Ben", cv_text=CV, status=CandidateStatus.SCREENED),
            Candidate(role_id=role.id, name="Chao", cv_text=CV),
        ]
    )
    await db_session.commit()

    response = await client.post(f"/api/roles/{role.id}/screenings")

    assert response.status_code == 202
    assert len(response.json()) == 2  # Amina and Chao, not Ben
    assert len(in_memory_jobs.jobs) == 2


# --- Worker side: running ---------------------------------------------------------


async def test_run_screening_completes(db_session, setup, graph):
    _, rubric, candidate = setup
    screening = await queued_screening(db_session, rubric, candidate)

    await run_screening(db_session, graph, screening.id)

    loaded = await with_scores(db_session, screening.id)
    assert loaded.status == ScreeningStatus.COMPLETED
    assert loaded.overall_score == 4.1
    assert loaded.recommendation == Recommendation.ADVANCE
    assert len(loaded.scores) == 3
    assert candidate.status == CandidateStatus.SCREENED


async def test_failed_criterion_makes_screening_incomplete(db_session, setup, graph, fake_scores):
    _, rubric, candidate = setup
    fake_scores["databases"] = None
    screening = await queued_screening(db_session, rubric, candidate)

    await run_screening(db_session, graph, screening.id)

    assert screening.status == ScreeningStatus.INCOMPLETE
    assert screening.overall_score is None


async def test_crash_marks_failed_and_reraises_for_retry(db_session, setup, graph, fake_scores):
    _, rubric, candidate = setup
    fake_scores["python_apis"] = "crash"
    screening = await queued_screening(db_session, rubric, candidate)

    with pytest.raises(RuntimeError, match="model API is down"):
        await run_screening(db_session, graph, screening.id)

    assert screening.status == ScreeningStatus.FAILED
    assert candidate.status == CandidateStatus.SCREENING_FAILED


async def test_running_twice_does_not_score_twice(db_session, setup, graph):
    _, rubric, candidate = setup
    screening = await queued_screening(db_session, rubric, candidate)

    await run_screening(db_session, graph, screening.id)
    await run_screening(db_session, graph, screening.id)

    loaded = await with_scores(db_session, screening.id)
    assert len(loaded.scores) == 3


async def test_worker_task_runs_the_screening(db_session, setup, graph, monkeypatch):
    _, rubric, candidate = setup
    screening = await queued_screening(db_session, rubric, candidate)

    @asynccontextmanager
    async def test_session():
        yield db_session

    monkeypatch.setattr(tasks, "open_session", test_session)
    monkeypatch.setattr(tasks, "screening_graph", graph)

    await tasks.screen_candidate(screening_id=str(screening.id))

    assert screening.status == ScreeningStatus.COMPLETED

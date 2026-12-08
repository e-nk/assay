import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from assay.agents.screener import graph as screener_graph
from assay.api.deps import get_screening_graph
from assay.db.models import (
    Candidate,
    CandidateStatus,
    Role,
    RoleStatus,
    Rubric,
    RubricStatus,
    Screening,
    ScreeningStatus,
)

RUBRIC_CONTENT = {
    "role_title": "Backend Engineer",
    "criteria": [
        {"id": "python_apis", "weight": 0.5},
        {"id": "databases", "weight": 0.3},
        {"id": "production", "weight": 0.2},
    ],
}


@pytest.fixture
async def setup(db_session: AsyncSession) -> tuple[Role, Rubric, Candidate]:
    role = Role(title="Backend Engineer", spec="A role. " * 10, status=RoleStatus.RUBRIC_APPROVED)
    rubric = Rubric(role=role, version=1, content=RUBRIC_CONTENT, status=RubricStatus.APPROVED)
    candidate = Candidate(role=role, name="Amina Otieno", cv_text="Built APIs. " * 30)
    db_session.add_all([role, rubric, candidate])
    await db_session.commit()
    return role, rubric, candidate


@pytest.fixture
def fake_scores(monkeypatch: pytest.MonkeyPatch, app) -> dict:
    """Scores the fake scorer returns. Tests can change them before screening."""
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
    graph = screener_graph.build_screening_graph()
    app.dependency_overrides[get_screening_graph] = lambda: graph
    return scores


def url(role, candidate) -> str:
    return f"/api/roles/{role.id}/candidates/{candidate.id}/screenings"


async def test_screening_completes(client, setup, fake_scores):
    role, rubric, candidate = setup

    response = await client.post(url(role, candidate))
    body = response.json()

    assert response.status_code == 201, response.text
    assert body["status"] == "completed"
    assert body["overall_score"] == 4.1
    assert body["recommendation"] == "advance"
    assert body["rubric_id"] == str(rubric.id)
    assert [s["criterion_id"] for s in body["scores"]] == ["databases", "production", "python_apis"]


async def test_failed_criterion_makes_screening_incomplete(client, setup, fake_scores):
    role, _, candidate = setup
    fake_scores["databases"] = None

    body = (await client.post(url(role, candidate))).json()

    assert body["status"] == "incomplete"
    assert body["overall_score"] is None
    assert body["recommendation"] is None
    databases = next(s for s in body["scores"] if s["criterion_id"] == "databases")
    assert databases["error"] == "gave up after 3 attempts"


async def test_no_approved_rubric_is_a_conflict(client, db_session, fake_scores):
    role = Role(title="Backend Engineer", spec="A role. " * 10)
    candidate = Candidate(role=role, name="Amina Otieno", cv_text="Built APIs. " * 30)
    db_session.add_all([role, candidate])
    await db_session.commit()

    response = await client.post(url(role, candidate))

    assert response.status_code == 409
    assert "no approved rubric" in response.json()["detail"]


async def test_rescreening_keeps_history(client, setup, fake_scores):
    role, _, candidate = setup
    await client.post(url(role, candidate))
    fake_scores["production"] = 4
    await client.post(url(role, candidate))

    body = (await client.get(url(role, candidate))).json()

    assert len(body) == 2
    assert [s["overall_score"] for s in body] == [4.1, 4.5]


async def test_crash_marks_screening_failed(client, setup, fake_scores, db_session):
    role, _, candidate = setup
    fake_scores["python_apis"] = "crash"

    with pytest.raises(RuntimeError, match="model API is down"):
        await client.post(url(role, candidate))

    status = await db_session.scalar(select(Candidate.status).where(Candidate.id == candidate.id))
    screening = await db_session.scalar(
        select(Screening).where(Screening.candidate_id == candidate.id)
    )
    assert status == CandidateStatus.SCREENING_FAILED
    assert screening.status == ScreeningStatus.FAILED
    assert "model API is down" in screening.error

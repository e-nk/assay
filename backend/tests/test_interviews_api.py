import hashlib
from datetime import UTC, datetime, timedelta

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from assay.agents.interviewer import graph as interviewer_graph
from assay.agents.interviewer.graph import build_interview_graph
from assay.api.deps import get_interview_graph
from assay.db.models import Candidate, Interview, Role, RoleStatus, Rubric, RubricStatus

RUBRIC_CONTENT = {
    "role_title": "Backend Engineer",
    "criteria": [
        {"id": "python_apis", "name": "APIs", "description": "Builds APIs", "weight": 0.5},
        {"id": "databases", "name": "DBs", "description": "Schema and SQL", "weight": 0.3},
        {"id": "production", "name": "Ops", "description": "Runs services", "weight": 0.2},
    ],
}


@pytest.fixture
async def setup(db_session: AsyncSession) -> tuple[Role, Candidate]:
    role = Role(title="Backend Engineer", spec="A role. " * 10, status=RoleStatus.RUBRIC_APPROVED)
    rubric = Rubric(role=role, version=1, content=RUBRIC_CONTENT, status=RubricStatus.APPROVED)
    candidate = Candidate(role=role, name="Amina Otieno", cv_text="Built APIs. " * 30)
    db_session.add_all([role, rubric, candidate])
    await db_session.commit()
    return role, candidate


@pytest.fixture
def fake_interview_graph(monkeypatch: pytest.MonkeyPatch, app):
    async def fake_pick(text, difficulty, exclude_ids):
        n = len(exclude_ids) + 1
        return {
            "id": f"q{n}",
            "prompt": f"Question {n}?",
            "difficulty": difficulty,
            "good_signals": [],
            "red_flags": [],
        }

    async def fake_assess(question, criterion, answer):
        return {
            "score": 4,
            "signals_hit": [],
            "red_flags_hit": [],
            "evidence": [],
            "note": "",
            "assessment_error": None,
        }

    monkeypatch.setattr(interviewer_graph, "assess_answer", fake_assess)
    graph = build_interview_graph(fake_pick, checkpointer=InMemorySaver())
    app.dependency_overrides[get_interview_graph] = lambda: graph
    return graph


async def invite(client, role, candidate) -> dict:
    response = await client.post(f"/api/roles/{role.id}/candidates/{candidate.id}/interviews")
    assert response.status_code == 201, response.text
    return response.json()


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


async def test_invite_stores_only_the_token_hash(client, setup, db_session):
    role, candidate = setup

    body = await invite(client, role, candidate)

    stored = await db_session.scalar(select(Interview.token_hash))
    assert stored == hashlib.sha256(body["invite_token"].encode()).hexdigest()
    assert body["invite_token"] not in stored


async def test_candidate_routes_need_a_valid_token(client, setup, fake_interview_graph):
    missing = await client.get("/api/candidate/interview")
    wrong = await client.get("/api/candidate/interview", headers=auth("not-a-real-token"))

    assert missing.status_code == 401
    assert wrong.status_code == 401
    assert wrong.headers["www-authenticate"] == "Bearer"


async def test_expired_invite_is_rejected(client, setup, db_session, fake_interview_graph):
    role, candidate = setup
    body = await invite(client, role, candidate)
    interview = await db_session.scalar(select(Interview))
    interview.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    await db_session.commit()

    response = await client.get("/api/candidate/interview", headers=auth(body["invite_token"]))

    assert response.status_code == 401


async def test_before_start_there_is_no_question(client, setup, fake_interview_graph):
    role, candidate = setup
    token = (await invite(client, role, candidate))["invite_token"]

    body = (await client.get("/api/candidate/interview", headers=auth(token))).json()

    assert body == {"status": "invited", "question": None}


async def test_start_returns_first_question_and_is_idempotent(client, setup, fake_interview_graph):
    role, candidate = setup
    token = (await invite(client, role, candidate))["invite_token"]

    first = (await client.post("/api/candidate/interview/start", headers=auth(token))).json()
    again = (await client.post("/api/candidate/interview/start", headers=auth(token))).json()
    current = (await client.get("/api/candidate/interview", headers=auth(token))).json()

    assert first["status"] == "in_progress"
    assert first["question"] == {"question": "Question 1?", "number": 1, "planned": 6}
    assert again == first
    assert current == first


async def test_candidate_view_never_contains_scores(client, setup, fake_interview_graph):
    role, candidate = setup
    token = (await invite(client, role, candidate))["invite_token"]

    body = (await client.post("/api/candidate/interview/start", headers=auth(token))).text

    for word in ("score", "signals", "red_flags", "note"):
        assert word not in body


async def test_reviewer_can_read_the_interview(client, setup):
    role, candidate = setup
    created = await invite(client, role, candidate)

    response = await client.get(
        f"/api/roles/{role.id}/candidates/{candidate.id}/interviews/{created['id']}"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "invited"
    assert "invite_token" not in response.json()

import hashlib
import json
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

    assert body["status"] == "invited"
    assert body["question"] is None


async def test_candidate_view_names_the_role_and_candidate(client, setup, fake_interview_graph):
    role, candidate = setup
    token = (await invite(client, role, candidate))["invite_token"]

    body = (await client.get("/api/candidate/interview", headers=auth(token))).json()

    assert body["role_title"] == "Backend Engineer"
    assert body["candidate_name"] == "Amina Otieno"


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


def parse_sse(text: str) -> list[tuple[str, dict]]:
    events = []
    for block in text.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines())
        events.append((lines["event"], json.loads(lines["data"])))
    return events


async def start(client, role, candidate) -> tuple[str, str]:
    created = await invite(client, role, candidate)
    token = created["invite_token"]
    await client.post("/api/candidate/interview/start", headers=auth(token))
    return token, created["id"]


async def answer(
    client, token, number: int, text: str = "A detailed answer with substance."
) -> list:
    response = await client.post(
        "/api/candidate/interview/answer",
        headers=auth(token),
        json={"question_number": number, "answer": text},
    )
    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")
    return parse_sse(response.text)


async def test_answer_streams_progress_then_the_next_question(client, setup, fake_interview_graph):
    role, candidate = setup
    token, _ = await start(client, role, candidate)

    events = await answer(client, token, number=1)

    assert [e for e, _ in events] == ["progress", "progress", "progress", "question"]
    assert [d["step"] for e, d in events if e == "progress"] == [
        "Answer received",
        "Answer reviewed",
        "Next question chosen",
    ]
    assert events[-1][1]["number"] == 2


async def test_full_interview_saves_the_transcript(client, setup, fake_interview_graph):
    role, candidate = setup
    token, interview_id = await start(client, role, candidate)

    for number in range(1, 7):
        events = await answer(client, token, number)

    assert events[-1] == ("completed", {"message": "Thank you. Your interview is complete."})
    view = (await client.get("/api/candidate/interview", headers=auth(token))).json()
    assert view["status"] == "completed"
    assert view["question"] is None

    record = (
        await client.get(
            f"/api/roles/{role.id}/candidates/{candidate.id}/interviews/{interview_id}"
        )
    ).json()
    assert record["status"] == "completed"
    assert len(record["turns"]) == 6
    assert record["summary"]["overall"] == 4.0
    assert record["completed_at"] is not None


async def test_stale_answer_is_refused(client, setup, fake_interview_graph):
    role, candidate = setup
    token, _ = await start(client, role, candidate)
    await answer(client, token, number=1)

    response = await client.post(
        "/api/candidate/interview/answer",
        headers=auth(token),
        json={"question_number": 1, "answer": "Answering question one again from another tab."},
    )

    assert response.status_code == 409
    assert "already answered" in response.json()["detail"]


async def test_cannot_answer_before_starting(client, setup, fake_interview_graph):
    role, candidate = setup
    token = (await invite(client, role, candidate))["invite_token"]

    response = await client.post(
        "/api/candidate/interview/answer",
        headers=auth(token),
        json={"question_number": 1, "answer": "An answer before the interview started."},
    )

    assert response.status_code == 409


async def test_stream_never_contains_scores(client, setup, fake_interview_graph):
    role, candidate = setup
    token, _ = await start(client, role, candidate)

    response = await client.post(
        "/api/candidate/interview/answer",
        headers=auth(token),
        json={"question_number": 1, "answer": "A detailed answer with substance."},
    )

    for word in ("score", "signals", "red_flags", "note"):
        assert word not in response.text

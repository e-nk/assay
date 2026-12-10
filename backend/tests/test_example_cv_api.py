import uuid
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from assay.db.models import ExampleCV, ExampleCVStatus, Role, RoleStatus, Rubric, RubricStatus

CV = "Example Candidate. Built and ran payment services in Python and Postgres. " * 20


@pytest.fixture
async def approved(db_session: AsyncSession, valid_rubric: dict[str, Any]):
    role = Role(
        title="Backend Engineer", spec="A backend role. " * 5, status=RoleStatus.RUBRIC_APPROVED
    )
    rubric = Rubric(role=role, version=1, content=valid_rubric, status=RubricStatus.APPROVED)
    db_session.add_all([role, rubric])
    await db_session.commit()
    return role, rubric


def url(role_id) -> str:
    return f"/api/roles/{role_id}/example-cv"


def score_row(criterion_id: str, score: int | None) -> dict[str, Any]:
    return {
        "criterion_id": criterion_id,
        "score": score,
        "evidence": ["Built and ran payment services"] if score else [],
        "reasoning": "Test row.",
        "error": None if score else "scoring failed",
    }


async def test_post_queues_an_example(client: AsyncClient, approved):
    role, rubric = approved

    response = await client.post(url(role.id))

    assert response.status_code == 202
    body = response.json()
    assert body["status"] == "queued"
    assert body["rubric_id"] == str(rubric.id)
    assert body["cv_text"] is None
    assert body["weak_criteria"] == []


async def test_second_post_while_pending_is_a_conflict(client: AsyncClient, approved):
    role, _ = approved
    await client.post(url(role.id))

    response = await client.post(url(role.id))

    assert response.status_code == 409
    assert "already being written" in response.json()["detail"]


async def test_post_without_an_approved_rubric_is_a_conflict(
    client: AsyncClient, db_session: AsyncSession
):
    role = Role(title="Draft role", spec="A role still being drafted. " * 3)
    db_session.add(role)
    await db_session.commit()

    response = await client.post(url(role.id))

    assert response.status_code == 409


async def test_get_before_any_example_is_not_found(client: AsyncClient, approved):
    role, _ = approved

    response = await client.get(url(role.id))

    assert response.status_code == 404


async def test_get_flags_criteria_that_scored_low(
    client: AsyncClient, approved, db_session: AsyncSession, valid_rubric: dict[str, Any]
):
    role, rubric = approved
    first, second, third = (c["id"] for c in valid_rubric["criteria"])
    db_session.add(
        ExampleCV(
            rubric_id=rubric.id,
            model="test",
            status=ExampleCVStatus.COMPLETED,
            cv_text=CV,
            scores=[score_row(first, 5), score_row(second, 3), score_row(third, None)],
            overall_score=None,
        )
    )
    await db_session.commit()

    body = (await client.get(url(role.id))).json()

    assert body["cv_text"] == CV
    assert [s["criterion_id"] for s in body["scores"]] == [first, second, third]
    assert body["weak_criteria"] == [second, third]


async def test_unknown_role_is_not_found(client: AsyncClient):
    response = await client.get(url(uuid.uuid4()))

    assert response.status_code == 404

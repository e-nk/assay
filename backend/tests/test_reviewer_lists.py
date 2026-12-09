from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from assay.db.models import (
    Candidate,
    Interview,
    InterviewStatus,
    Recommendation,
    Report,
    ReviewerDecision,
    Role,
    RoleStatus,
    Rubric,
    RubricStatus,
    Screening,
    ScreeningStatus,
)

T0 = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
CV = "Built payment APIs in Python and Postgres. " * 10


@pytest.fixture
async def world(db_session: AsyncSession, valid_rubric: dict[str, Any]):
    role = Role(
        title="Backend Engineer", spec="A backend role. " * 5, status=RoleStatus.RUBRIC_APPROVED
    )
    rubric = Rubric(role=role, version=1, content=valid_rubric, status=RubricStatus.APPROVED)
    fresh = Candidate(role=role, name="Ben Ochieng", cv_text=CV, created_at=T0)
    busy = Candidate(
        role=role, name="Amina Otieno", cv_text=CV, created_at=T0 + timedelta(minutes=1)
    )
    db_session.add_all([role, rubric, fresh, busy])
    await db_session.commit()
    return role, rubric, fresh, busy


def _interview(candidate, rubric, at, token_char, status=InterviewStatus.INVITED) -> Interview:
    return Interview(
        candidate_id=candidate.id,
        rubric_id=rubric.id,
        token_hash=token_char * 64,
        expires_at=at + timedelta(days=7),
        status=status,
        created_at=at,
    )


async def test_new_candidate_has_no_activity(client: AsyncClient, world):
    role, _, _, _ = world

    body = (await client.get(f"/api/roles/{role.id}/candidates")).json()

    ben = next(c for c in body if c["name"] == "Ben Ochieng")
    assert ben["latest_screening"] is None
    assert ben["latest_interview"] is None
    assert ben["latest_report"] is None
    assert "cv_text" not in ben


async def test_list_shows_the_newest_screening_interview_and_report(
    client: AsyncClient, world, db_session: AsyncSession
):
    role, rubric, _, busy = world
    older = Screening(
        candidate_id=busy.id,
        rubric_id=rubric.id,
        model="test",
        status=ScreeningStatus.COMPLETED,
        overall_score=3.2,
        recommendation=Recommendation.REVIEW,
        created_at=T0 + timedelta(minutes=2),
    )
    newer = Screening(
        candidate_id=busy.id,
        rubric_id=rubric.id,
        model="test",
        status=ScreeningStatus.QUEUED,
        created_at=T0 + timedelta(minutes=3),
    )
    db_session.add_all([older, newer])
    await db_session.commit()
    db_session.add_all(
        [
            _interview(busy, rubric, T0 + timedelta(minutes=4), "a"),
            _interview(busy, rubric, T0 + timedelta(minutes=5), "b", InterviewStatus.IN_PROGRESS),
            Report(
                candidate_id=busy.id,
                rubric_id=rubric.id,
                screening_id=older.id,
                overall_score=3.9,
                recommendation=Recommendation.ADVANCE,
                criteria=[],
                model="test",
                decision=ReviewerDecision.HOLD,
                created_at=T0 + timedelta(minutes=6),
            ),
        ]
    )
    await db_session.commit()

    body = (await client.get(f"/api/roles/{role.id}/candidates")).json()

    assert [c["name"] for c in body] == ["Ben Ochieng", "Amina Otieno"]
    amina = body[1]
    assert amina["latest_screening"]["status"] == "queued"
    assert amina["latest_screening"]["overall_score"] is None
    assert amina["latest_interview"]["status"] == "in_progress"
    assert amina["latest_report"]["recommendation"] == "advance"
    assert amina["latest_report"]["decision"] == "hold"


async def test_reviewer_lists_a_candidates_interviews_newest_first(
    client: AsyncClient, world, db_session: AsyncSession
):
    role, rubric, _, busy = world
    db_session.add_all(
        [
            _interview(busy, rubric, T0, "c"),
            _interview(busy, rubric, T0 + timedelta(hours=1), "d", InterviewStatus.COMPLETED),
        ]
    )
    await db_session.commit()

    response = await client.get(f"/api/roles/{role.id}/candidates/{busy.id}/interviews")

    assert response.status_code == 200
    body = response.json()
    assert [i["status"] for i in body] == ["completed", "invited"]
    assert all("token_hash" not in i and "invite_token" not in i for i in body)


async def test_interview_list_is_scoped_to_the_role(
    client: AsyncClient, world, db_session: AsyncSession
):
    _, _, _, busy = world
    other = Role(title="Data Engineer", spec="A data role. " * 5)
    db_session.add(other)
    await db_session.commit()

    response = await client.get(f"/api/roles/{other.id}/candidates/{busy.id}/interviews")

    assert response.status_code == 404

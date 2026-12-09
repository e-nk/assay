from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from assay.agents.screener.graph import recommend
from assay.db.models import (
    Candidate,
    CandidateStatus,
    Recommendation,
    Role,
    RoleStatus,
    Rubric,
    RubricStatus,
    Screening,
    ScreeningScore,
    ScreeningStatus,
)

CV = "Built payment APIs in Python and Postgres. " * 10


@pytest.fixture
async def make_screening(db_session: AsyncSession, valid_rubric: dict[str, Any]):
    """Build a role, rubric, candidate and screening with the given agent scores."""

    async def build(scores: dict[str, int | None], status: ScreeningStatus):
        role = Role(
            title="Backend Engineer", spec="A backend role. " * 5, status=RoleStatus.RUBRIC_APPROVED
        )
        rubric = Rubric(role=role, version=1, content=valid_rubric, status=RubricStatus.APPROVED)
        candidate = Candidate(
            role=role, name="Amina Otieno", cv_text=CV, status=CandidateStatus.SCREENED
        )
        db_session.add_all([role, rubric, candidate])
        await db_session.commit()

        screening = Screening(
            candidate_id=candidate.id, rubric_id=rubric.id, model="test", status=status
        )
        if status == ScreeningStatus.COMPLETED:
            weights = {c["id"]: c["weight"] for c in valid_rubric["criteria"]}
            overall = round(sum(weights[k] * v for k, v in scores.items()), 2)
            screening.overall_score = overall
            screening.recommendation = Recommendation(recommend(overall))
        db_session.add(screening)
        await db_session.commit()
        db_session.add_all(
            ScreeningScore(
                screening_id=screening.id,
                criterion_id=cid,
                score=value,
                error=None if value is not None else "scoring failed",
            )
            for cid, value in scores.items()
        )
        await db_session.commit()
        base = f"/api/roles/{role.id}/candidates/{candidate.id}/screenings/{screening.id}"
        return base

    return build


async def override(client: AsyncClient, base: str, criterion_id: str, score: int) -> dict:
    response = await client.patch(
        f"{base}/scores/{criterion_id}", json={"score": score, "note": "Reviewer correction"}
    )
    assert response.status_code == 200, response.text
    return response.json()


async def test_override_recomputes_score_and_recommendation(client, make_screening):
    base = await make_screening(
        {"python_apis": 2, "postgres_integrity": 3, "production_ownership": 4},
        ScreeningStatus.COMPLETED,
    )

    await override(client, base, "python_apis", 5)
    body = (await client.get(base)).json()

    assert body["overall_score"] == pytest.approx(4.05)
    assert body["recommendation"] == str(recommend(4.05))


async def test_override_keeps_the_agents_own_score(client, make_screening):
    base = await make_screening(
        {"python_apis": 2, "postgres_integrity": 3, "production_ownership": 4},
        ScreeningStatus.COMPLETED,
    )

    row = await override(client, base, "python_apis", 5)

    assert row["score"] == 2
    assert row["reviewer_score"] == 5
    assert row["reviewed_by"] == "reviewer@test.dev"


async def test_override_can_fill_the_gap_in_an_incomplete_screening(client, make_screening):
    base = await make_screening(
        {"python_apis": None, "postgres_integrity": 3, "production_ownership": 4},
        ScreeningStatus.INCOMPLETE,
    )
    assert (await client.get(base)).json()["overall_score"] is None

    await override(client, base, "python_apis", 4)
    body = (await client.get(base)).json()

    assert body["overall_score"] == pytest.approx(3.65)
    assert body["recommendation"] == str(recommend(3.65))
    assert body["status"] == "incomplete"


async def test_score_stays_empty_while_any_criterion_has_no_score(client, make_screening):
    base = await make_screening(
        {"python_apis": None, "postgres_integrity": None, "production_ownership": 4},
        ScreeningStatus.INCOMPLETE,
    )

    await override(client, base, "python_apis", 4)
    body = (await client.get(base)).json()

    assert body["overall_score"] is None
    assert body["recommendation"] is None

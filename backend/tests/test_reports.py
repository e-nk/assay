import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from assay.agents.report import writer
from assay.agents.report.combine import combine
from assay.agents.report.schemas import ReportNarrative, ReportPoint
from assay.agents.report.writer import unsupported_quotes
from assay.db.models import (
    Candidate,
    Role,
    RoleStatus,
    Rubric,
    RubricStatus,
    Screening,
    ScreeningScore,
    ScreeningStatus,
)

RUBRIC = {
    "role_title": "Backend Engineer",
    "criteria": [
        {"id": "apis", "name": "APIs", "weight": 0.6},
        {"id": "dbs", "name": "Databases", "weight": 0.4},
    ],
}


# --- Combining, in code ---------------------------------------------------------------


def test_screening_only():
    result = combine(RUBRIC, {"apis": {"score": 4}, "dbs": {"score": 2}}, {})

    assert [r["final"] for r in result["criteria"]] == [4.0, 2.0]
    assert result["overall_score"] == 3.2
    assert result["recommendation"] == "review"


def test_interview_is_blended_in():
    result = combine(RUBRIC, {"apis": {"score": 4}, "dbs": {"score": 2}}, {"dbs": 4.0})

    assert result["criteria"][1]["final"] == 3.2  # 0.4 * 2 + 0.6 * 4


def test_reviewer_override_beats_the_screener():
    result = combine(RUBRIC, {"apis": {"score": 5, "reviewer_score": 2}, "dbs": {"score": 2}}, {})

    assert result["criteria"][0]["screening"] == 2
    assert result["criteria"][0]["screening_overridden"] is True


def test_missing_score_means_no_recommendation():
    result = combine(RUBRIC, {"apis": {"score": 4}}, {})

    assert result["overall_score"] is None
    assert result["recommendation"] is None


def test_narrative_quotes_must_come_from_the_evidence():
    evidence = [
        {"criterion_id": "apis", "source": "cv", "quote": "Built a FastAPI payments service"}
    ]
    narrative = ReportNarrative(
        summary="Strong API work.",
        strengths=[ReportPoint(text="Ships APIs.", evidence=["built a fastapi payments service"])],
        concerns=[ReportPoint(text="Invented.", evidence=["Led a team of forty engineers"])],
        follow_ups=[],
    )

    assert unsupported_quotes(narrative, evidence) == ["Led a team of forty engineers"]


# --- The API ---------------------------------------------------------------------------


@pytest.fixture
async def screened(db_session: AsyncSession):
    role = Role(title="Backend Engineer", spec="A role. " * 10, status=RoleStatus.RUBRIC_APPROVED)
    rubric = Rubric(role=role, version=1, content=RUBRIC, status=RubricStatus.APPROVED)
    candidate = Candidate(role=role, name="Amina Otieno", cv_text="Built APIs. " * 30)
    db_session.add_all([role, rubric, candidate])
    await db_session.commit()

    screening = Screening(
        candidate_id=candidate.id,
        rubric_id=rubric.id,
        model="test",
        status=ScreeningStatus.COMPLETED,
        overall_score=3.2,
    )
    db_session.add(screening)
    await db_session.commit()
    db_session.add_all(
        [
            ScreeningScore(
                screening_id=screening.id,
                criterion_id="apis",
                score=4,
                evidence=["Built APIs."],
                reasoning="",
                attempts=1,
            ),
            ScreeningScore(
                screening_id=screening.id,
                criterion_id="dbs",
                score=2,
                evidence=[],
                reasoning="",
                attempts=1,
            ),
        ]
    )
    await db_session.commit()
    return role, candidate, screening


@pytest.fixture
def fake_writer(monkeypatch):
    async def fake(role_title, criteria, evidence):
        return ReportNarrative(summary="Fine.", strengths=[], concerns=[], follow_ups=[]), None

    monkeypatch.setattr(writer, "write_narrative", fake)


def base(role, candidate) -> str:
    return f"/api/roles/{role.id}/candidates/{candidate.id}"


async def test_report_combines_scores(client, screened, fake_writer):
    role, candidate, _ = screened

    response = await client.post(f"{base(role, candidate)}/reports")
    body = response.json()

    assert response.status_code == 201, response.text
    assert body["overall_score"] == 3.2
    assert body["recommendation"] == "review"
    assert body["narrative"]["summary"] == "Fine."


async def test_override_changes_the_next_report(client, screened, fake_writer):
    role, candidate, screening = screened

    patched = await client.patch(
        f"{base(role, candidate)}/screenings/{screening.id}/scores/dbs",
        json={"score": 5, "note": "Clear integrity work the screener missed."},
    )
    body = (await client.post(f"{base(role, candidate)}/reports")).json()

    assert patched.json()["reviewer_score"] == 5
    assert body["overall_score"] == 4.4  # 0.6 * 4 + 0.4 * 5
    assert body["criteria"][1]["screening_overridden"] is True


async def test_report_needs_a_screening(client, db_session, fake_writer):
    role = Role(title="Backend Engineer", spec="A role. " * 10, status=RoleStatus.RUBRIC_APPROVED)
    rubric = Rubric(role=role, version=1, content=RUBRIC, status=RubricStatus.APPROVED)
    candidate = Candidate(role=role, name="Ben", cv_text="Built APIs. " * 30)
    db_session.add_all([role, rubric, candidate])
    await db_session.commit()

    response = await client.post(f"{base(role, candidate)}/reports")

    assert response.status_code == 409


async def test_reviewer_decision_is_recorded(client, screened, fake_writer):
    role, candidate, _ = screened
    report = (await client.post(f"{base(role, candidate)}/reports")).json()

    response = await client.post(
        f"{base(role, candidate)}/reports/{report['id']}/decision",
        json={"decision": "hold", "note": "Strong APIs; want a database deep-dive first."},
    )
    body = response.json()

    assert body["decision"] == "hold"
    assert body["recommendation"] == "review"  # the AI's recommendation is untouched
    assert body["decided_at"] is not None
    assert body["decided_by"] == "reviewer@test.dev"

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

from assay.agents.rubric.schemas import Rubric
from assay.api.schemas.reports import ReportRead
from assay.api.schemas.roles import RubricRead
from assay.main import create_app

NOW = datetime.now(UTC)


def _row(cid: str, weight: float, screening: int | None, interview: float | None) -> dict:
    final = None
    if screening is not None and interview is not None:
        final = round(0.4 * screening + 0.6 * interview, 2)
    return {
        "criterion_id": cid,
        "name": cid,
        "weight": weight,
        "screening": screening,
        "screening_overridden": False,
        "interview": interview,
        "final": final,
    }


def _report(rows: list[dict]) -> SimpleNamespace:
    return SimpleNamespace(
        id=uuid.uuid4(),
        candidate_id=uuid.uuid4(),
        rubric_id=uuid.uuid4(),
        screening_id=uuid.uuid4(),
        interview_id=uuid.uuid4(),
        overall_score=None,
        recommendation=None,
        criteria=rows,
        narrative=None,
        narrative_error=None,
        model="test",
        decision=None,
        decision_note=None,
        decided_at=None,
        decided_by=None,
        created_at=NOW,
    )


def test_shared_test_rubric_is_valid(valid_rubric: dict[str, Any]):
    Rubric.model_validate(valid_rubric)


def test_rubric_read_types_content_from_orm_dict(valid_rubric: dict[str, Any]):
    row = SimpleNamespace(
        id=uuid.uuid4(),
        version=1,
        status="proposed",
        content=valid_rubric,
        feedback=None,
        approved_at=None,
        created_at=NOW,
    )
    read = RubricRead.model_validate(row)
    assert read.content.criteria[0].weight == 0.4
    assert read.content.criteria[1].weak_signals == []


def test_report_scores_are_weighted_from_rows():
    rows = [_row("a", 0.5, 4, 5.0), _row("b", 0.3, 3, 4.0), _row("c", 0.2, 4, 3.0)]
    dumped = ReportRead.model_validate(_report(rows)).model_dump()
    assert dumped["screening_score"] == 3.7
    assert dumped["interview_score"] == 4.3


def test_report_scores_are_none_when_any_value_is_missing():
    rows = [_row("a", 0.5, 4, None), _row("b", 0.5, None, 4.0)]
    dumped = ReportRead.model_validate(_report(rows)).model_dump()
    assert dumped["screening_score"] is None
    assert dumped["interview_score"] is None


def test_openapi_describes_the_typed_shapes():
    schemas = create_app().openapi()["components"]["schemas"]
    for name in ("Rubric", "Criterion", "ReportCriterion", "ReportNarrative", "ReportPoint"):
        assert name in schemas
    assert "screening_score" in schemas["ReportRead"]["properties"]

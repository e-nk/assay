import pytest
from pydantic import ValidationError

from assay.agents.rubric.schemas import Rubric


def make_criterion(cid: str, weight: float) -> dict:
    return {
        "id": cid,
        "name": cid.replace("_", " ").title(),
        "description": "Measures something.",
        "weight": weight,
        "strong_evidence": ["Did the thing in production."],
    }


def make_rubric(*criteria: dict) -> dict:
    return {
        "role_title": "Backend Engineer",
        "seniority": "senior",
        "summary": "Needs APIs and databases.",
        "criteria": list(criteria),
    }


def test_valid_rubric_passes():
    rubric = Rubric.model_validate(
        make_rubric(
            make_criterion("python_apis", 0.4),
            make_criterion("databases", 0.35),
            make_criterion("production", 0.25),
        )
    )
    assert len(rubric.criteria) == 3


def test_weights_must_sum_to_one():
    data = make_rubric(
        make_criterion("python_apis", 0.5),
        make_criterion("databases", 0.4),
        make_criterion("production", 0.3),
    )
    with pytest.raises(ValidationError, match="sum to 1.0"):
        Rubric.model_validate(data)


def test_criterion_ids_must_be_unique():
    data = make_rubric(
        make_criterion("python_apis", 0.4),
        make_criterion("python_apis", 0.35),
        make_criterion("production", 0.25),
    )
    with pytest.raises(ValidationError, match="unique"):
        Rubric.model_validate(data)


def test_criterion_id_must_be_snake_case():
    data = make_rubric(
        make_criterion("Python APIs", 0.4),
        make_criterion("databases", 0.35),
        make_criterion("production", 0.25),
    )
    with pytest.raises(ValidationError):
        Rubric.model_validate(data)

import pytest
from langchain_core.messages import AIMessage
from pydantic import ValidationError

from assay.agents.models import raw_output_args
from assay.agents.screener import graph as screener_graph
from assay.agents.screener.evidence import find_missing_quotes
from assay.agents.screener.schemas import CriterionScore

CV = "Built a Django REST API for shipment tracking\nused by 40 warehouses."

RUBRIC = {
    "criteria": [
        {"id": "python_apis", "weight": 0.5},
        {"id": "databases", "weight": 0.3},
        {"id": "production", "weight": 0.2},
    ]
}


# --- Evidence -----------------------------------------------------------------


def test_exact_quote_is_found():
    assert find_missing_quotes(["Built a Django REST API"], CV) == []


def test_quote_across_a_line_break_is_found():
    assert find_missing_quotes(["shipment tracking used by 40 warehouses"], CV) == []


def test_paraphrase_is_rejected():
    assert find_missing_quotes(["Built APIs for warehouses"], CV) == ["Built APIs for warehouses"]


# --- Schema -------------------------------------------------------------------


def test_score_above_one_needs_evidence():
    with pytest.raises(ValidationError, match="needs at least one quote"):
        CriterionScore(score=3, evidence=[], reasoning="Looks fine.")


def test_score_of_one_may_have_no_evidence():
    assert CriterionScore(score=1, evidence=[], reasoning="Nothing found.").score == 1


# --- Arithmetic and thresholds ------------------------------------------------


@pytest.mark.parametrize(
    ("overall", "expected"),
    [(4.0, "advance"), (3.99, "review"), (3.0, "review"), (2.99, "decline")],
)
def test_recommendation_thresholds(overall, expected):
    assert screener_graph.recommend(overall) == expected


def test_summarize_weights_scores():
    state = {
        "rubric": RUBRIC,
        "scores": [
            {"criterion_id": "python_apis", "score": 5},
            {"criterion_id": "databases", "score": 4},
            {"criterion_id": "production", "score": 2},
        ],
    }
    result = screener_graph.summarize(state)

    assert result["overall_score"] == 4.1  # 0.5*5 + 0.3*4 + 0.2*2
    assert result["recommendation"] == "advance"


def test_summarize_refuses_to_score_with_a_failed_criterion():
    state = {
        "rubric": RUBRIC,
        "scores": [
            {"criterion_id": "python_apis", "score": 5},
            {"criterion_id": "databases", "score": None},
            {"criterion_id": "production", "score": 2},
        ],
    }
    result = screener_graph.summarize(state)

    assert result["overall_score"] is None
    assert result["failed_criteria"] == ["databases"]


# --- The whole graph, with a fake scorer ---------------------------------------


async def test_graph_scores_every_criterion_in_parallel(monkeypatch):
    seen: list[str] = []

    async def fake_score(task):
        seen.append(task["criterion"]["id"])
        return {"scores": [{"criterion_id": task["criterion"]["id"], "score": 4}]}

    monkeypatch.setattr(screener_graph, "score_criterion", fake_score)
    graph = screener_graph.build_screening_graph()

    result = await graph.ainvoke({"rubric": RUBRIC, "cv_text": CV})

    assert sorted(seen) == ["databases", "production", "python_apis"]
    assert len(result["scores"]) == 3
    assert result["overall_score"] == 4.0


def test_fan_out_carries_the_prompt_version():
    sends = screener_graph.fan_out({"rubric": RUBRIC, "cv_text": CV, "prompt_version": "v2"})

    assert {s.arg["prompt_version"] for s in sends} == {"v2"}


def test_raw_output_from_a_tool_call():
    raw = AIMessage(content="", tool_calls=[{"name": "x", "args": {"score": 3}, "id": "1"}])

    assert raw_output_args(raw) == {"score": 3}


def test_raw_output_from_json_text():
    assert raw_output_args(AIMessage(content='{"score": 3}')) == {"score": 3}

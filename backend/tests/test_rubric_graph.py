from typing import Any

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from assay.agents.rubric import graph as rubric_graph

VALID_RUBRIC = {
    "role_title": "Backend Engineer",
    "seniority": "senior",
    "summary": "APIs and databases.",
    "criteria": [
        {
            "id": "python_apis",
            "name": "APIs",
            "description": "x",
            "weight": 0.5,
            "strong_evidence": ["Shipped APIs."],
            "weak_signals": [],
        },
        {
            "id": "databases",
            "name": "DBs",
            "description": "x",
            "weight": 0.3,
            "strong_evidence": ["Wrote migrations."],
            "weak_signals": [],
        },
        {
            "id": "production",
            "name": "Ops",
            "description": "x",
            "weight": 0.2,
            "strong_evidence": ["Ran on-call."],
            "weak_signals": [],
        },
    ],
}


# --- Routing: plain functions, plain tests ------------------------------------


def test_valid_draft_goes_to_review():
    assert rubric_graph.after_draft({"draft_ok": True}) == "review"


def test_invalid_draft_is_repaired():
    assert rubric_graph.after_draft({"draft_ok": False, "attempts": 1}) == "draft"


def test_gives_up_after_max_attempts():
    state = {"draft_ok": False, "attempts": rubric_graph.MAX_ATTEMPTS}
    assert rubric_graph.after_draft(state) == "failed"


def test_truncated_draft_fails_immediately():
    state = {"draft_ok": False, "truncated": True, "attempts": 1}
    assert rubric_graph.after_draft(state) == "failed"


# --- The whole graph, with a fake draft node -----------------------------------


def run_with_fake_draft(monkeypatch) -> tuple[Any, dict, list[dict]]:
    calls: list[dict] = []

    def fake_draft(state):
        calls.append(dict(state))
        return {"rubric": VALID_RUBRIC, "draft_ok": True, "attempts": 1}

    monkeypatch.setattr(rubric_graph, "draft", fake_draft)
    graph = rubric_graph.build_rubric_graph(checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": "test-thread"}}
    return graph, config, calls


def test_graph_pauses_for_review_then_approves(monkeypatch):
    graph, config, _ = run_with_fake_draft(monkeypatch)

    result = graph.invoke({"role_spec": "Backend role"}, config)
    assert result["__interrupt__"][0].value["rubric"] == VALID_RUBRIC

    result = graph.invoke(Command(resume={"action": "approve"}), config)
    assert result["status"] == "approved"
    assert "__interrupt__" not in result


def test_revision_sends_feedback_back_to_draft(monkeypatch):
    graph, config, calls = run_with_fake_draft(monkeypatch)

    graph.invoke({"role_spec": "Backend role"}, config)
    graph.invoke(Command(resume={"action": "revise", "feedback": "Add ledgers"}), config)

    assert len(calls) == 2
    assert calls[1]["feedback"] == "Add ledgers"

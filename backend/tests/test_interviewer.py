import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from assay.agents.interviewer import graph as interviewer_graph
from assay.agents.interviewer.assess import assess_answer
from assay.agents.interviewer.graph import build_interview_graph, next_difficulty, plan_criteria

RUBRIC = {
    "criteria": [
        {"id": "python_apis", "name": "APIs", "description": "Builds APIs", "weight": 0.5},
        {"id": "databases", "name": "DBs", "description": "Schema and SQL", "weight": 0.3},
        {"id": "production", "name": "Ops", "description": "Runs services", "weight": 0.2},
    ]
}


# --- Pure decisions ----------------------------------------------------------------


def test_plan_targets_weight_times_evidence_gap():
    scores = {"python_apis": 5, "databases": 2, "production": None}

    # priorities: apis 0.5*1=0.5, databases 0.3*4=1.2, production 0.2*5=1.0
    assert plan_criteria(RUBRIC, scores, max_criteria=2) == ["databases", "production"]


@pytest.mark.parametrize(
    ("current", "score", "expected"),
    [(2, 5, 3), (3, 5, 3), (2, 1, 1), (1, 1, 1), (2, 3, 2), (2, None, 2)],
)
def test_next_difficulty(current, score, expected):
    assert next_difficulty(current, score) == expected


async def test_short_answer_scores_one_without_calling_the_model():
    result = await assess_answer(
        question={"good_signals": [], "red_flags": []}, criterion={}, answer="  idk  "
    )

    assert result["score"] == 1
    assert result["note"] == "No substantive answer."


# --- The whole graph, with fake retrieval and a fake assessor --------------------------


async def run_interview(monkeypatch, pick, scores) -> tuple[dict, int]:
    score_iter = iter(scores)

    async def fake_assess(question, criterion, answer):
        return {
            "score": next(score_iter),
            "signals_hit": [],
            "red_flags_hit": [],
            "evidence": [],
            "note": "",
            "assessment_error": None,
        }

    monkeypatch.setattr(interviewer_graph, "assess_answer", fake_assess)
    graph = build_interview_graph(pick, checkpointer=InMemorySaver())
    config = {"configurable": {"thread_id": "test"}}

    result = await graph.ainvoke({"rubric": RUBRIC, "screening_scores": {}}, config)
    asked = 0
    while "__interrupt__" in result:
        asked += 1
        result = await graph.ainvoke(Command(resume=f"answer number {asked}"), config)
    return result, asked


def recording_picker(picks: list, skip: str | None = None):
    async def pick(text, difficulty, exclude_ids):
        name = text.split(":")[0]
        if name == skip:
            return None
        picks.append((name, difficulty, list(exclude_ids)))
        n = len(picks)
        return {
            "id": f"q{n}",
            "prompt": f"Question {n}?",
            "difficulty": difficulty,
            "good_signals": [],
            "red_flags": [],
        }

    return pick


async def test_interview_adapts_difficulty_and_never_repeats(monkeypatch):
    picks: list = []

    result, asked = await run_interview(
        monkeypatch, recording_picker(picks), scores=[5, 2, 4, 4, 1, 1]
    )

    assert asked == 6
    # each criterion starts at 2; a 5 or 4 raises the next question, a 1 lowers it
    assert [difficulty for _, difficulty, _ in picks] == [2, 3, 2, 3, 2, 1]
    assert picks[-1][2] == ["q1", "q2", "q3", "q4", "q5"]
    # apis (3.5 avg, w 0.5) + databases (4.0, w 0.3) + production (1.0, w 0.2) = 3.15
    assert result["summary"]["overall"] == 3.15


async def test_criterion_with_no_questions_is_skipped(monkeypatch):
    picks: list = []

    result, asked = await run_interview(
        monkeypatch, recording_picker(picks, skip="DBs"), scores=[3, 3, 3, 3]
    )

    assert asked == 4
    assert "databases" not in result["summary"]["criterion_averages"]
    assert result["summary"]["overall"] == 3.0

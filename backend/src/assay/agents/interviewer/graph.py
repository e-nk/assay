from collections.abc import Awaitable, Callable
from typing import Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from assay.agents.interviewer.assess import assess_answer

MAX_CRITERIA = 3
QUESTIONS_PER_CRITERION = 2
START_DIFFICULTY = 2

QuestionPicker = Callable[[str, int, list[str]], Awaitable[dict[str, Any] | None]]


class InterviewState(TypedDict, total=False):
    rubric: dict[str, Any]
    screening_scores: dict[str, int | None]
    plan: list[str]  # criterion ids to probe, in order
    criterion_index: int
    asked_in_criterion: int
    difficulty: int
    current: dict[str, Any] | None  # the question about to be asked
    turns: list[dict[str, Any]]  # question, answer and assessment, one per question
    summary: dict[str, Any]


# --- Pure decisions: no I/O, easy to test ------------------------------------------


def plan_criteria(
    rubric: dict[str, Any],
    screening_scores: dict[str, int | None],
    max_criteria: int = MAX_CRITERIA,
) -> list[str]:
    """Probe criteria that matter most AND where the screener found least evidence."""

    def priority(criterion: dict[str, Any]) -> float:
        score = screening_scores.get(criterion["id"]) or 1  # unknown counts as no evidence
        return criterion["weight"] * (5 - score + 1)

    ranked = sorted(rubric["criteria"], key=priority, reverse=True)
    return [c["id"] for c in ranked[:max_criteria]]


def next_difficulty(current: int, score: int | None) -> int:
    if score is None:
        return current
    if score >= 4:
        return min(current + 1, 3)
    if score <= 2:
        return max(current - 1, 1)
    return current


def _criterion(state: InterviewState, criterion_id: str) -> dict[str, Any]:
    return next(c for c in state["rubric"]["criteria"] if c["id"] == criterion_id)


# --- Nodes that need no outside tools ------------------------------------------------


def plan(state: InterviewState) -> dict[str, Any]:
    return {
        "plan": plan_criteria(state["rubric"], state.get("screening_scores", {})),
        "criterion_index": 0,
        "asked_in_criterion": 0,
        "difficulty": START_DIFFICULTY,
        "current": None,
        "turns": [],
    }


def ask(state: InterviewState) -> dict[str, Any]:
    current = state["current"]
    answer = interrupt(
        {
            "question": current["prompt"],
            "number": len(state["turns"]) + 1,
            "planned": len(state["plan"]) * QUESTIONS_PER_CRITERION,
        }
    )
    turn = {
        "criterion_id": current["criterion_id"],
        "question_id": current["id"],
        "question": current["prompt"],
        "difficulty": current["difficulty"],
        "answer": str(answer),
    }
    return {"turns": [*state["turns"], turn]}


async def assess(state: InterviewState) -> dict[str, Any]:
    turn = state["turns"][-1]
    result = await assess_answer(
        question=state["current"],
        criterion=_criterion(state, turn["criterion_id"]),
        answer=turn["answer"],
    )
    turns = [*state["turns"][:-1], {**turn, **result}]
    asked = state["asked_in_criterion"] + 1

    if asked >= QUESTIONS_PER_CRITERION:
        return {
            "turns": turns,
            "criterion_index": state["criterion_index"] + 1,
            "asked_in_criterion": 0,
            "difficulty": START_DIFFICULTY,
            "current": None,
        }
    return {
        "turns": turns,
        "asked_in_criterion": asked,
        "difficulty": next_difficulty(state["difficulty"], result["score"]),
        "current": None,
    }


def finish(state: InterviewState) -> dict[str, Any]:
    weights = {c["id"]: c["weight"] for c in state["rubric"]["criteria"]}
    scores: dict[str, list[int]] = {}
    for turn in state["turns"]:
        if turn.get("score") is not None:
            scores.setdefault(turn["criterion_id"], []).append(turn["score"])

    averages = {cid: round(sum(s) / len(s), 2) for cid, s in scores.items()}
    total_weight = sum(weights[cid] for cid in averages)
    overall = (
        round(sum(weights[cid] * avg for cid, avg in averages.items()) / total_weight, 2)
        if total_weight
        else None
    )
    return {
        "summary": {
            "criterion_averages": averages,
            "overall": overall,
            "questions_asked": len(state["turns"]),
        }
    }


def after_choose(state: InterviewState) -> Literal["ask", "finish"]:
    return "ask" if state.get("current") else "finish"


# --- Assembly: the one node that needs retrieval is built here ------------------------


def build_interview_graph(pick_question: QuestionPicker, checkpointer=None):
    async def choose_question(state: InterviewState) -> dict[str, Any]:
        index = state["criterion_index"]
        asked = state["asked_in_criterion"]
        exclude = [t["question_id"] for t in state["turns"]]

        while index < len(state["plan"]):
            criterion = _criterion(state, state["plan"][index])
            query = f"{criterion['name']}: {criterion['description']}"
            question = await pick_question(query, state["difficulty"], exclude)
            if question is not None:
                return {
                    "current": {**question, "criterion_id": criterion["id"]},
                    "criterion_index": index,
                    "asked_in_criterion": asked,
                }
            index, asked = index + 1, 0  # nothing left for this criterion: move on

        return {"current": None, "criterion_index": index}

    builder = StateGraph(InterviewState)
    builder.add_node("plan", plan)
    builder.add_node("choose_question", choose_question)
    builder.add_node("ask", ask)
    builder.add_node("assess", assess)
    builder.add_node("finish", finish)

    builder.add_edge(START, "plan")
    builder.add_edge("plan", "choose_question")
    builder.add_conditional_edges("choose_question", after_choose)
    builder.add_edge("ask", "assess")
    builder.add_edge("assess", "choose_question")
    builder.add_edge("finish", END)

    return builder.compile(checkpointer=checkpointer)

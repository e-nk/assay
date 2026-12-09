import operator
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from assay.agents.models import get_structured_model, raw_output_args
from assay.agents.screener.evidence import find_missing_quotes
from assay.agents.screener.prompts import build_score_messages
from assay.agents.screener.schemas import CriterionScore
from assay.core.config import get_settings

MAX_ATTEMPTS = 3
ADVANCE_AT = 4.0
REVIEW_AT = 3.0


class ScreeningState(TypedDict, total=False):
    rubric: dict[str, Any]
    cv_text: str
    prompt_version: str
    scores: Annotated[list[dict[str, Any]], operator.add]
    overall_score: float | None
    recommendation: str | None
    failed_criteria: list[str]


class CriterionTask(TypedDict):
    criterion: dict[str, Any]
    cv_text: str
    prompt_version: str


# --- Fan-out ------------------------------------------------------------------


def fan_out(state: ScreeningState) -> list[Send]:
    version = state.get("prompt_version") or get_settings().screener_prompt_version
    return [
        Send(
            "score_criterion",
            {"criterion": c, "cv_text": state["cv_text"], "prompt_version": version},
        )
        for c in state["rubric"]["criteria"]
    ]


# --- Nodes --------------------------------------------------------------------


async def score_criterion(task: CriterionTask) -> dict[str, Any]:
    criterion, cv_text = task["criterion"], task["cv_text"]
    model = get_structured_model(CriterionScore)
    last_output: dict[str, Any] | None = None
    last_error: str | None = None

    for attempt in range(1, MAX_ATTEMPTS + 1):
        messages = build_score_messages(
            criterion, cv_text, last_output, last_error, task["prompt_version"]
        )
        result = await model.ainvoke(messages)
        raw = result["raw"]
        last_output = raw_output_args(raw)

        if result["parsing_error"] is not None:
            last_error = str(result["parsing_error"])
            continue

        parsed: CriterionScore = result["parsed"]
        missing = find_missing_quotes(parsed.evidence, cv_text)
        if missing:
            last_error = "These quotes are not in the CV word for word: " + " | ".join(missing)
            continue

        return {
            "scores": [
                {"criterion_id": criterion["id"], **parsed.model_dump(), "attempts": attempt}
            ]
        }

    return {
        "scores": [
            {
                "criterion_id": criterion["id"],
                "score": None,
                "evidence": [],
                "reasoning": "",
                "attempts": MAX_ATTEMPTS,
                "error": last_error,
            }
        ]
    }


def recommend(overall: float) -> str:
    if overall >= ADVANCE_AT:
        return "advance"
    if overall >= REVIEW_AT:
        return "review"
    return "decline"


def summarize(state: ScreeningState) -> dict[str, Any]:
    failed = [s["criterion_id"] for s in state["scores"] if s["score"] is None]
    if failed:
        return {"failed_criteria": failed, "overall_score": None, "recommendation": None}

    weights = {c["id"]: c["weight"] for c in state["rubric"]["criteria"]}
    overall = sum(weights[s["criterion_id"]] * s["score"] for s in state["scores"])
    return {
        "failed_criteria": [],
        "overall_score": round(overall, 2),
        "recommendation": recommend(overall),
    }


# --- Assembly -----------------------------------------------------------------


def build_screening_graph(checkpointer=None):
    builder = StateGraph(ScreeningState)
    builder.add_node("score_criterion", score_criterion)
    builder.add_node("summarize", summarize)

    builder.add_conditional_edges(START, fan_out, ["score_criterion"])
    builder.add_edge("score_criterion", "summarize")
    builder.add_edge("summarize", END)

    return builder.compile(checkpointer=checkpointer)

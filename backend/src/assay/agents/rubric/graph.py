from typing import Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from assay.agents.models import get_agent_model
from assay.agents.rubric.prompts import build_draft_messages
from assay.agents.rubric.schemas import Rubric

MAX_ATTEMPTS = 3


class RubricState(TypedDict, total=False):
    role_spec: str
    rubric: dict[str, Any] | None  # last valid rubric
    draft_ok: bool  # did the latest draft validate?
    truncated: bool  # did the latest draft hit max_tokens?
    attempts: int  # drafts since the last review
    last_output: dict[str, Any] | None  # the failed draft, for repair
    last_error: str | None  # why it failed
    feedback: str | None  # reviewer's change request
    status: Literal["approved", "revising", "failed"]


# --- Nodes -------------------------------------------------------------------


async def draft(state: RubricState) -> dict[str, Any]:
    model = get_agent_model().with_structured_output(Rubric, include_raw=True)
    messages = build_draft_messages(
        role_spec=state["role_spec"],
        current_rubric=state.get("rubric"),
        feedback=state.get("feedback"),
        last_output=state.get("last_output"),
        last_error=state.get("last_error"),
    )
    result = await model.ainvoke(messages)
    raw = result["raw"]
    attempts = state.get("attempts", 0) + 1
    truncated = raw.response_metadata.get("stop_reason") == "max_tokens"

    if result["parsing_error"] is not None or truncated:
        return {
            "draft_ok": False,
            "truncated": truncated,
            "attempts": attempts,
            "last_output": raw.tool_calls[0]["args"] if raw.tool_calls else None,
            "last_error": str(result["parsing_error"]),
        }

    return {
        "rubric": result["parsed"].model_dump(),
        "draft_ok": True,
        "truncated": False,
        "attempts": attempts,
        "last_output": None,
        "last_error": None,
    }


def review(state: RubricState) -> dict[str, Any]:
    decision = interrupt({"rubric": state["rubric"]})

    if decision.get("action") == "approve":
        return {"status": "approved", "feedback": None}
    return {
        "status": "revising",
        "feedback": decision.get("feedback", ""),
        "attempts": 0,
        "last_output": None,
        "last_error": None,
    }


def failed(state: RubricState) -> dict[str, Any]:
    return {"status": "failed"}


# --- Routing -----------------------------------------------------------------


def after_draft(state: RubricState) -> Literal["review", "draft", "failed"]:
    if state.get("draft_ok"):
        return "review"
    if state.get("truncated") or state.get("attempts", 0) >= MAX_ATTEMPTS:
        return "failed"
    return "draft"


def after_review(state: RubricState) -> Literal["draft", "__end__"]:
    return END if state.get("status") == "approved" else "draft"


# --- Assembly ----------------------------------------------------------------


def build_rubric_graph(checkpointer=None):
    builder = StateGraph(RubricState)
    builder.add_node("draft", draft)
    builder.add_node("review", review)
    builder.add_node("failed", failed)

    builder.add_edge(START, "draft")
    builder.add_conditional_edges("draft", after_draft)
    builder.add_conditional_edges("review", after_review)
    builder.add_edge("failed", END)

    return builder.compile(checkpointer=checkpointer)

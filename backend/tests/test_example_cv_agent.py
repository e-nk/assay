import copy
from typing import Any

from langchain_core.runnables import RunnableLambda

from assay.agents.examples.example_cv import (
    SYSTEM_PROMPT,
    ExampleCVDraft,
    build_messages,
    write_example_cv,
)

CV = "Example Candidate. Built and ran payment services in Python and Postgres. " * 20


def test_prompt_lists_criteria_heaviest_first(valid_rubric: dict[str, Any]):
    rubric = copy.deepcopy(valid_rubric)
    rubric["criteria"].reverse()  # lightest first, so the prompt has to sort

    request = build_messages(rubric)[1].content

    expected = sorted(rubric["criteria"], key=lambda c: c["weight"], reverse=True)
    positions = [request.index(c["name"]) for c in expected]
    assert positions == sorted(positions)


def test_prompt_includes_every_strong_evidence_line(valid_rubric: dict[str, Any]):
    request = build_messages(valid_rubric)[1].content

    for c in valid_rubric["criteria"]:
        for line in c["strong_evidence"]:
            assert line in request


def test_prompt_never_asks_for_weak_signals(valid_rubric: dict[str, Any]):
    request = build_messages(valid_rubric)[1].content

    for c in valid_rubric["criteria"]:
        for line in c.get("weak_signals", []):
            assert line not in request


def test_system_prompt_rules_out_personal_details():
    for banned in ("age", "gender", "universities", "fictional company names"):
        assert banned in SYSTEM_PROMPT


async def test_write_returns_the_model_text(valid_rubric: dict[str, Any]):
    fake = RunnableLambda(lambda _messages: ExampleCVDraft(cv_text=CV))

    text = await write_example_cv(valid_rubric, model=fake)

    assert text == CV

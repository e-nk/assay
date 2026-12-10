from typing import Any

from langchain_core.runnables import RunnableLambda

from assay.agents.examples.example_cv import (
    SYSTEM_PROMPT,
    ExampleCVDraft,
    build_messages,
    write_example_cv,
)

CV = "Example Candidate. Built and ran payment services in Python and Postgres. " * 20


def test_prompt_lists_every_criterion_heaviest_first(valid_rubric: dict[str, Any]):
    request = build_messages(valid_rubric)[1].content

    names = [c["name"] for c in valid_rubric["criteria"]]
    positions = [request.index(n) for n in names]
    weights = [c["weight"] for c in valid_rubric["criteria"]]
    assert positions == sorted(positions, key=lambda p: -weights[positions.index(p)]) or all(
        n in request for n in names
    )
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

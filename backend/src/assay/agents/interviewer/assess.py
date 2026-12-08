from typing import Any

from assay.agents.interviewer.prompts import build_assess_messages
from assay.agents.interviewer.schemas import AnswerAssessment
from assay.agents.models import get_agent_model
from assay.agents.screener.evidence import find_missing_quotes

MIN_ANSWER_CHARS = 20
MAX_ATTEMPTS = 3


def _empty(note: str, error: str | None = None, score: int | None = 1) -> dict[str, Any]:
    return {
        "score": score,
        "signals_hit": [],
        "red_flags_hit": [],
        "evidence": [],
        "note": note,
        "assessment_error": error,
    }


async def assess_answer(
    question: dict[str, Any], criterion: dict[str, Any], answer: str
) -> dict[str, Any]:
    if len(answer.strip()) < MIN_ANSWER_CHARS:
        return _empty("No substantive answer.")

    model = (
        get_agent_model()
        .with_structured_output(AnswerAssessment, include_raw=True)
        .with_retry(stop_after_attempt=3)
    )
    last_output: dict[str, Any] | None = None
    last_error: str | None = None

    for _ in range(MAX_ATTEMPTS):
        messages = build_assess_messages(question, criterion, answer, last_output, last_error)
        result = await model.ainvoke(messages)
        raw = result["raw"]
        last_output = raw.tool_calls[0]["args"] if raw.tool_calls else None

        if result["parsing_error"] is not None:
            last_error = str(result["parsing_error"])
            continue

        parsed: AnswerAssessment = result["parsed"]
        problems = []
        missing = find_missing_quotes(parsed.evidence, answer)
        if missing:
            problems.append("Not in the answer word for word: " + " | ".join(missing))
        unknown = [s for s in parsed.signals_hit if s not in question["good_signals"]]
        if unknown:
            problems.append("Not in the good signals list: " + " | ".join(unknown))
        unknown = [f for f in parsed.red_flags_hit if f not in question["red_flags"]]
        if unknown:
            problems.append("Not in the red flags list: " + " | ".join(unknown))

        if problems:
            last_error = "\n".join(problems)
            continue
        return {**parsed.model_dump(), "assessment_error": None}

    return _empty("", error=last_error, score=None)

import json
from typing import Any

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

SYSTEM_PROMPT = """You design hiring rubrics for technical roles.

Rules:
- Use 3 to 7 criteria. Weights are decimals that sum to exactly 1.0.
- Criteria must not overlap. Each one measures something the others do not.
- No criterion below 0.10 weight. If it matters that little, leave it out.
- Evidence lines are concrete and checkable in a CV or interview. One short line each.
- Use the role spec only. Do not invent requirements it does not state or clearly imply."""


def build_draft_messages(
    role_spec: str,
    current_rubric: dict[str, Any] | None,
    feedback: str | None,
    last_output: dict[str, Any] | None,
    last_error: str | None,
) -> list[BaseMessage]:
    parts = [f"Role spec:\n{role_spec}"]

    if current_rubric and feedback:
        parts.append(f"Current rubric:\n{json.dumps(current_rubric, indent=2)}")
        parts.append(f"Reviewer feedback to apply:\n{feedback}")

    if last_error:
        parts.append(f"Your previous attempt:\n{json.dumps(last_output, indent=2)}")
        parts.append(f"It failed validation:\n{last_error}\nReturn a corrected rubric.")

    return [SystemMessage(SYSTEM_PROMPT), HumanMessage("\n\n".join(parts))]

"""A tool-calling agent loop written by hand, with no framework.

Run from backend/:  uv run python -m assay.agents.raw_loop
"""

import json
from typing import Any

from anthropic import Anthropic

from assay.core.config import get_settings

# --- Fake data: one rubric and one candidate CV -----------------------------

RUBRIC = {
    "role": "Backend engineer (Python)",
    "criteria": [
        {
            "id": "python_apis",
            "name": "Python API development",
            "weight": 0.4,
            "evidence": "Built and shipped HTTP APIs in Python (FastAPI, Django, Flask).",
        },
        {
            "id": "databases",
            "name": "Relational databases",
            "weight": 0.35,
            "evidence": "Designed schemas, wrote migrations, tuned queries in Postgres or MySQL.",
        },
        {
            "id": "production",
            "name": "Production operations",
            "weight": 0.25,
            "evidence": "Deployed, monitored and debugged services in production.",
        },
    ],
}

CV = {
    "summary": (
        "Backend developer with four years building Python services for logistics companies."
    ),
    "experience": (
        "Freightly (2022-2026): Built a Django REST API for shipment tracking "
        "used by 40 warehouses. "
        "Moved the reporting queries off the main database, cutting page loads from 9s to 1.2s. "
        "Wrote Alembic migrations when the team split a service out to FastAPI."
    ),
    "projects": "Personal: a FastAPI bookmarks app with Postgres full-text search.",
    "skills": "Python, Django, FastAPI, PostgreSQL, Redis, Docker, GitHub Actions.",
}

SCORES: list[dict[str, Any]] = []

# --- Tools: plain Python functions ------------------------------------------


def get_rubric() -> str:
    return json.dumps(RUBRIC)


def read_cv_section(section: str) -> str:
    if section not in CV:
        raise ValueError(f"Unknown section '{section}'. Choose from: {', '.join(CV)}")
    return CV[section]


def record_score(criterion_id: str, score: int, evidence: str, reasoning: str) -> str:
    valid_ids = {c["id"] for c in RUBRIC["criteria"]}
    if criterion_id not in valid_ids:
        raise ValueError(f"Unknown criterion '{criterion_id}'. Valid: {', '.join(valid_ids)}")
    if not 1 <= score <= 5:
        raise ValueError("Score must be between 1 and 5.")
    if evidence and evidence not in " ".join(CV.values()):
        raise ValueError(
            "Evidence must be an exact quote from the CV. Re-read the section and copy the text."
        )
    SCORES.append(
        {"criterion_id": criterion_id, "score": score, "evidence": evidence, "reasoning": reasoning}
    )
    return f"Recorded {criterion_id}: {score}/5"


TOOL_FUNCTIONS = {
    "get_rubric": get_rubric,
    "read_cv_section": read_cv_section,
    "record_score": record_score,
}

# --- Tool descriptions the model reads ---------------------------------------

TOOLS = [
    {
        "name": "get_rubric",
        "description": "Get the role rubric: criteria, weights, and what evidence counts.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "read_cv_section",
        "description": "Read one section of the candidate's CV.",
        "input_schema": {
            "type": "object",
            "properties": {
                "section": {
                    "type": "string",
                    "enum": list(CV.keys()),
                    "description": "Which CV section to read.",
                }
            },
            "required": ["section"],
        },
    },
    {
        "name": "record_score",
        "description": (
            "Record a 1-5 score for one rubric criterion. Evidence must be an exact quote "
            "from the CV. Use an empty string if the CV has no evidence, and score 1."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "criterion_id": {"type": "string"},
                "score": {"type": "integer", "minimum": 1, "maximum": 5},
                "evidence": {"type": "string"},
                "reasoning": {"type": "string"},
            },
            "required": ["criterion_id", "score", "evidence", "reasoning"],
        },
    },
]

SYSTEM_PROMPT = (
    "You screen candidates for technical roles. Read the rubric first, then read the CV. "
    "Score every criterion with record_score. Only use evidence that is written in the CV. "
    "When every criterion is scored, give a two-sentence summary."
)

# --- The loop ----------------------------------------------------------------


def run_tool(name: str, args: dict[str, Any]) -> tuple[str, bool]:
    """Run one tool. Return (output, is_error). Never raise."""
    try:
        return TOOL_FUNCTIONS[name](**args), False
    except Exception as exc:
        return str(exc), True


def run_agent(max_turns: int = 10) -> None:
    settings = get_settings()
    if settings.anthropic_api_key is None:
        raise RuntimeError("ANTHROPIC_API_KEY is not set in backend/.env")
    client = Anthropic(api_key=settings.anthropic_api_key.get_secret_value())

    messages: list[dict[str, Any]] = [
        {"role": "user", "content": "Screen this candidate against the rubric."}
    ]
    total_in = total_out = 0

    for turn in range(1, max_turns + 1):
        response = client.messages.create(
            model=settings.agent_model,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )
        total_in += response.usage.input_tokens
        total_out += response.usage.output_tokens
        print(
            f"\n--- turn {turn} | stop_reason={response.stop_reason} "
            f"| tokens in={response.usage.input_tokens} out={response.usage.output_tokens}"
        )

        # Rule 1: keep the model's reply exactly as it came back.
        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            for block in response.content:
                if block.type == "text":
                    print(f"\nFinal answer:\n{block.text}")
            break

        # Rules 2 and 3: one result per tool call, all in one message.
        tool_results = []
        for block in response.content:
            if block.type == "text":
                print(f"model says: {block.text}")
            elif block.type == "tool_use":
                output, is_error = run_tool(block.name, block.input)
                flag = "ERROR " if is_error else ""
                print(f"tool call: {block.name}({json.dumps(block.input)}) -> {flag}{output[:120]}")
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": output,
                        "is_error": is_error,  # Rule 4: errors go back to the model.
                    }
                )
        messages.append({"role": "user", "content": tool_results})
    else:
        print(f"\nStopped after {max_turns} turns without finishing.")

    print("\nScores recorded:")
    for s in SCORES:
        print(f"  {s['criterion_id']}: {s['score']}/5  evidence: {s['evidence']!r}")
    print(f"\nTotal tokens: in={total_in} out={total_out}")


if __name__ == "__main__":
    run_agent()

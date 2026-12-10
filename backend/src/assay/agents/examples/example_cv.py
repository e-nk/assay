import json
from typing import Any

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.runnables import Runnable
from pydantic import BaseModel, Field

from assay.agents.models import get_agent_model

SYSTEM_PROMPT = """You write one fictional example CV that shows what excellent evidence
looks like for a role. Hiring reviewers use it to calibrate what a top score means.

Rules:
- Plain text, 350 to 550 words, with the usual sections: summary, experience, projects, skills.
- Use fictional company names. Never use real companies, real products or real people.
- The person is called "Example Candidate". Add no age, date of birth, gender, nationality,
  address, photo description or other personal details.
- Name no universities, schools or certifications. Mention education only if a criterion
  asks for it, and then only in general terms.
- Show every criterion through concrete things the person did: systems built, decisions
  made, problems solved, with measurable results where they fit.
- Cover each criterion's strong evidence. Never rely on its weak signals.
- Never copy the rubric's wording or criterion names, and never mention scores or levels.
- Write it as a strong, well-organised CV, not a list of keywords."""


class ExampleCVDraft(BaseModel):
    cv_text: str = Field(min_length=1_200, max_length=5_000)


def build_messages(rubric: dict[str, Any]) -> list[BaseMessage]:
    """The prompt for one example CV, heaviest criteria first."""
    criteria = sorted(rubric["criteria"], key=lambda c: c["weight"], reverse=True)
    targets = [
        {
            "criterion": c["name"],
            "what_it_measures": c["description"],
            "share_of_score": f"{round(c['weight'] * 100)}%",
            "evidence_to_show": c["strong_evidence"],
        }
        for c in criteria
    ]
    request = (
        f"Role: {rubric['role_title']}\n"
        f"Seniority: {rubric.get('seniority', 'not stated')}\n"
        f"What the role needs most: {rubric.get('summary', '')}\n\n"
        f"Criteria to evidence, heaviest first:\n{json.dumps(targets, indent=2)}\n\n"
        "Write the CV."
    )
    return [SystemMessage(SYSTEM_PROMPT), HumanMessage(request)]


def default_model() -> Runnable:
    return (
        get_agent_model()
        .with_structured_output(ExampleCVDraft, method="json_schema")
        .with_retry(stop_after_attempt=3)
    )


async def write_example_cv(rubric: dict[str, Any], model: Runnable | None = None) -> str:
    """Write a fictional CV built to score top marks on every criterion of the rubric."""
    draft: ExampleCVDraft = await (model or default_model()).ainvoke(build_messages(rubric))
    return draft.cv_text

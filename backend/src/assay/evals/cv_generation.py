import asyncio
import json
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, Field

from assay.agents.models import get_agent_model
from assay.evals.screening_data import NAMES, SyntheticCV, plan_profiles

LEVELS = {
    1: "No evidence at all. The CV does not touch this area.",
    2: "Mentioned only: a skill listed or a job title, with nothing showing what they did.",
    3: "Some real evidence: at least one concrete thing they did in this area.",
    4: "Strong evidence: concrete work that matches the criterion's strong evidence.",
    5: "Several strong pieces of evidence, with measurable impact or clear depth.",
}

SYSTEM_PROMPT = """You write realistic, fictional software engineering CVs
for testing a hiring tool.

Rules:
- Plain text, 250 to 450 words, with the usual sections (summary, experience, projects, skills).
- Use fictional company names. Never use real companies.
- Show each criterion at exactly the level requested, through what the person did.
  Never state levels, scores or the rubric's wording directly.
- For level 2, use the kind of thing listed under the criterion's weak signals.
- Vary tone, layout and career paths between CVs. Not every CV is polished."""


class GeneratedCV(BaseModel):
    cv_text: str = Field(min_length=600, max_length=4_000)


def _request(rubric: dict[str, Any], name: str, levels: dict[str, int]) -> str:
    targets = []
    for c in rubric["criteria"]:
        level = levels[c["id"]]
        targets.append(
            {
                "criterion": c["name"],
                "description": c["description"],
                "strong_evidence": c["strong_evidence"],
                "weak_signals": c.get("weak_signals", []),
                "level": level,
                "what_that_means": LEVELS[level],
            }
        )
    return (
        f"Role: {rubric['role_title']}\n"
        f"Candidate name: {name}\n\n"
        f"Criteria and the level to show for each:\n{json.dumps(targets, indent=2)}\n\n"
        "Write the CV."
    )


async def generate_cvs(
    rubric: dict[str, Any], n: int, existing: list[SyntheticCV], concurrency: int = 4
) -> tuple[list[SyntheticCV], list[str]]:
    model = (
        get_agent_model()
        .with_structured_output(GeneratedCV, method="json_schema")
        .with_retry(stop_after_attempt=3)
    )
    criteria_ids = [c["id"] for c in rubric["criteria"]]
    profiles = plan_profiles(criteria_ids, n)
    done = {cv.id for cv in existing}
    limit = asyncio.Semaphore(concurrency)

    async def one(index: int) -> SyntheticCV:
        cv_id = f"cv-{index + 1:03d}"
        name = NAMES[index % len(NAMES)]
        levels = profiles[index]
        async with limit:
            result = await model.ainvoke(
                [SystemMessage(SYSTEM_PROMPT), HumanMessage(_request(rubric, name, levels))]
            )
        return SyntheticCV(id=cv_id, name=name, planted=levels, cv_text=result.cv_text)

    todo = [i for i in range(n) if f"cv-{i + 1:03d}" not in done]
    results = await asyncio.gather(*(one(i) for i in todo), return_exceptions=True)

    cvs = list(existing)
    failed = []
    for index, result in zip(todo, results, strict=True):
        if isinstance(result, BaseException):
            failed.append(f"cv-{index + 1:03d}: {type(result).__name__}")
        else:
            cvs.append(result)
    return cvs, failed

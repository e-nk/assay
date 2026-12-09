from typing import Any

from assay.agents.report.prompts import build_report_messages
from assay.agents.report.schemas import ReportNarrative
from assay.agents.screener.evidence import normalise
from assay.agents.structured import generate_validated


def unsupported_quotes(narrative: ReportNarrative, evidence: list[dict[str, str]]) -> list[str]:
    """Quotes in the narrative that don't come from the gathered evidence."""
    pool = [normalise(e["quote"]) for e in evidence]
    points = [*narrative.strengths, *narrative.concerns]
    return [q for p in points for q in p.evidence if not any(normalise(q) in item for item in pool)]


async def write_narrative(
    role_title: str, criteria: list[dict[str, Any]], evidence: list[dict[str, str]]
) -> tuple[ReportNarrative | None, str | None]:
    def validate(narrative: ReportNarrative) -> list[str]:
        bad = unsupported_quotes(narrative, evidence)
        return [f"Not in the evidence list: {' | '.join(bad)}"] if bad else []

    return await generate_validated(
        ReportNarrative,
        lambda last_output, last_error: build_report_messages(
            role_title, criteria, evidence, last_output, last_error
        ),
        validate,
    )

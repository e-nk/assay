from typing import Any

from assay.agents.screener.graph import recommend

SCREENING_WEIGHT = 0.4
INTERVIEW_WEIGHT = 0.6


def combine(
    rubric: dict[str, Any],
    screening: dict[str, dict[str, Any]],
    interview_averages: dict[str, float],
) -> dict[str, Any]:
    """Final score per criterion: reviewer override beats screener; interview blended in."""
    rows = []
    for c in rubric["criteria"]:
        s = screening.get(c["id"], {})
        screen = s.get("reviewer_score") or s.get("score")
        interview = interview_averages.get(c["id"])

        if screen is None:
            final = interview
        elif interview is None:
            final = float(screen)
        else:
            final = round(SCREENING_WEIGHT * screen + INTERVIEW_WEIGHT * interview, 2)

        rows.append(
            {
                "criterion_id": c["id"],
                "name": c["name"],
                "weight": c["weight"],
                "screening": screen,
                "screening_overridden": s.get("reviewer_score") is not None,
                "interview": interview,
                "final": final,
            }
        )

    if any(r["final"] is None for r in rows):
        return {"criteria": rows, "overall_score": None, "recommendation": None}
    overall = round(sum(r["weight"] * r["final"] for r in rows), 2)
    return {"criteria": rows, "overall_score": overall, "recommendation": recommend(overall)}

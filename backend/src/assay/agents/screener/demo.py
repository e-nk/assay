"""Screen one CV in the terminal.

Run from backend/:  uv run python -m assay.agents.screener.demo
"""

import asyncio

from assay.agents.screener.graph import build_screening_graph

RUBRIC = {
    "role_title": "Backend Engineer",
    "seniority": "senior",
    "summary": "Python APIs, relational databases and production ownership.",
    "criteria": [
        {
            "id": "python_apis",
            "name": "Python API development",
            "description": "Building and shipping HTTP APIs in Python.",
            "weight": 0.4,
            "strong_evidence": ["Designed and shipped a Python API used in production."],
            "weak_signals": ["Lists FastAPI or Django in skills with no project."],
        },
        {
            "id": "databases",
            "name": "Relational databases",
            "description": "Schema design, migrations and query performance.",
            "weight": 0.35,
            "strong_evidence": ["Improved query performance with measured results."],
            "weak_signals": ["Lists PostgreSQL in skills only."],
        },
        {
            "id": "production",
            "name": "Production operations",
            "description": "Running, monitoring and debugging live services.",
            "weight": 0.25,
            "strong_evidence": ["Was on call and resolved incidents."],
            "weak_signals": ["Mentions Docker with no deployment detail."],
        },
    ],
}

CV_TEXT = """Amina Otieno
Backend developer, Nairobi

Experience
Freightly (2022-2026), Backend Developer
- Built a Django REST API for shipment tracking used by 40 warehouses.
- Moved the reporting queries off the main database, cutting page loads
  from 9s to 1.2s.
- Wrote Alembic migrations when the team split a service out to FastAPI.

Projects
- A FastAPI bookmarks app with Postgres full-text search.

Skills
Python, Django, FastAPI, PostgreSQL, Redis, Docker, GitHub Actions.
"""


async def main() -> None:
    graph = build_screening_graph()
    result = await graph.ainvoke({"rubric": RUBRIC, "cv_text": CV_TEXT})

    for s in sorted(result["scores"], key=lambda s: s["criterion_id"]):
        print(f"\n{s['criterion_id']}: {s['score']}/5  (attempts: {s['attempts']})")
        for quote in s["evidence"]:
            print(f'   "{quote}"')
        print(f"   {s['reasoning'] or s.get('error')}")

    print(f"\nOverall: {result['overall_score']}  ->  {result['recommendation']}")
    if result["failed_criteria"]:
        print(f"Failed criteria: {result['failed_criteria']}")


if __name__ == "__main__":
    asyncio.run(main())

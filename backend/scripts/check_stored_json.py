"""Check stored JSONB against the typed response schemas. Read-only.

Run from backend/:  uv run python scripts/check_stored_json.py
Exit code 1 means at least one row would make an endpoint return 500.
"""

import asyncio
import sys

from pydantic import TypeAdapter, ValidationError
from sqlalchemy import select

from assay.agents.report.schemas import ReportNarrative
from assay.agents.rubric.schemas import Rubric
from assay.api.schemas.reports import ReportCriterion
from assay.db.models import Report
from assay.db.models import Rubric as RubricRow
from assay.db.session import SessionLocal, engine

criteria_adapter = TypeAdapter(list[ReportCriterion])


async def main() -> int:
    failures = 0
    async with SessionLocal() as session:
        for row in (await session.scalars(select(RubricRow))).all():
            try:
                Rubric.model_validate(row.content)
            except ValidationError as exc:
                failures += 1
                print(f"rubric {row.id} v{row.version} ({row.status}): {exc.error_count()} errors")
                print(f"  {exc.errors()[0]['loc']}: {exc.errors()[0]['msg']}")

        for row in (await session.scalars(select(Report))).all():
            try:
                criteria_adapter.validate_python(row.criteria)
                if row.narrative is not None:
                    ReportNarrative.model_validate(row.narrative)
            except ValidationError as exc:
                failures += 1
                print(f"report {row.id}: {exc.error_count()} errors")
                print(f"  {exc.errors()[0]['loc']}: {exc.errors()[0]['msg']}")

    await engine.dispose()
    print("all stored rows valid" if failures == 0 else f"{failures} invalid rows")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))

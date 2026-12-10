from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from assay.db.models import (
    ExampleCV,
    ExampleCVStatus,
    Role,
    RoleStatus,
    Rubric,
    RubricStatus,
)
from assay.services.example_cvs import latest_example, queue_example, run_example
from assay.services.exceptions import ExampleCVInProgress, ExampleCVNotFound, NoApprovedRubric

CV = "Example Candidate. Built and ran payment services in Python and Postgres. " * 20
T0 = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)


@pytest.fixture
async def approved(db_session: AsyncSession, valid_rubric: dict[str, Any]):
    role = Role(
        title="Backend Engineer", spec="A backend role. " * 5, status=RoleStatus.RUBRIC_APPROVED
    )
    rubric = Rubric(role=role, version=1, content=valid_rubric, status=RubricStatus.APPROVED)
    db_session.add_all([role, rubric])
    await db_session.commit()
    return role, rubric


class FakeScreeningGraph:
    """Returns top scores for every criterion, in reverse rubric order."""

    def __init__(self, rubric: dict[str, Any]):
        self.rubric = rubric
        self.calls = 0

    async def ainvoke(self, state: dict[str, Any]) -> dict[str, Any]:
        self.calls += 1
        scores = [
            {
                "criterion_id": c["id"],
                "score": 5,
                "evidence": ["Built and ran payment services"],
                "reasoning": "Clear evidence.",
                "attempts": 1,
            }
            for c in reversed(state["rubric"]["criteria"])
        ]
        return {
            "scores": scores,
            "overall_score": 5.0,
            "recommendation": "advance",
            "failed_criteria": [],
        }


async def fake_writer(rubric: dict[str, Any]) -> str:
    return CV


async def failing_writer(rubric: dict[str, Any]) -> str:
    raise RuntimeError("model unavailable")


async def test_queue_creates_a_queued_example_and_defers_the_job(
    db_session, approved, in_memory_jobs
):
    role, rubric = approved

    example = await queue_example(db_session, role.id)

    assert example.status == ExampleCVStatus.QUEUED
    assert example.rubric_id == rubric.id
    tasks = [job["task_name"] for job in in_memory_jobs.jobs.values()]
    assert tasks == ["generate_example_cv"]


async def test_cannot_queue_twice_while_one_is_pending(db_session, approved):
    role, _ = approved
    await queue_example(db_session, role.id)

    with pytest.raises(ExampleCVInProgress):
        await queue_example(db_session, role.id)


async def test_queue_needs_an_approved_rubric(db_session):
    role = Role(title="Draft role", spec="A role still being drafted. " * 3)
    db_session.add(role)
    await db_session.commit()

    with pytest.raises(NoApprovedRubric):
        await queue_example(db_session, role.id)


async def test_run_writes_screens_and_stores_in_rubric_order(db_session, approved, valid_rubric):
    role, _ = approved
    example = await queue_example(db_session, role.id)
    graph = FakeScreeningGraph(valid_rubric)

    await run_example(db_session, graph, example.id, write_cv=fake_writer)

    assert example.status == ExampleCVStatus.COMPLETED
    assert example.cv_text == CV
    assert example.overall_score == 5.0
    assert [s["criterion_id"] for s in example.scores] == [
        c["id"] for c in valid_rubric["criteria"]
    ]
    assert all(s["score"] == 5 for s in example.scores)


async def test_a_completed_example_is_never_rewritten(db_session, approved, valid_rubric):
    role, _ = approved
    example = await queue_example(db_session, role.id)
    graph = FakeScreeningGraph(valid_rubric)
    await run_example(db_session, graph, example.id, write_cv=fake_writer)

    await run_example(db_session, graph, example.id, write_cv=failing_writer)

    assert graph.calls == 1
    assert example.status == ExampleCVStatus.COMPLETED


async def test_a_writer_failure_marks_the_example_failed(db_session, approved, valid_rubric):
    role, _ = approved
    example = await queue_example(db_session, role.id)

    with pytest.raises(RuntimeError):
        await run_example(
            db_session, FakeScreeningGraph(valid_rubric), example.id, write_cv=failing_writer
        )

    assert example.status == ExampleCVStatus.FAILED
    assert example.error == "model unavailable"


async def test_latest_example_is_the_newest(db_session, approved):
    role, rubric = approved
    older = ExampleCV(
        rubric_id=rubric.id, model="test", status=ExampleCVStatus.COMPLETED, created_at=T0
    )
    newer = ExampleCV(
        rubric_id=rubric.id,
        model="test",
        status=ExampleCVStatus.FAILED,
        created_at=T0 + timedelta(hours=1),
    )
    db_session.add_all([older, newer])
    await db_session.commit()

    example = await latest_example(db_session, role.id)

    assert example.id == newer.id


async def test_latest_example_raises_when_there_is_none(db_session, approved):
    role, _ = approved

    with pytest.raises(ExampleCVNotFound):
        await latest_example(db_session, role.id)

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from assay.agents.report import writer
from assay.agents.report.combine import combine
from assay.core.config import get_settings
from assay.db.models import (
    Candidate,
    Interview,
    InterviewStatus,
    Recommendation,
    Report,
    ReviewerDecision,
    Screening,
    ScreeningStatus,
)
from assay.services.candidates import get_candidate
from assay.services.exceptions import NoScreeningYet, ReportNotFound
from assay.services.screenings import approved_rubric


async def create_report(
    session: AsyncSession, role_id: uuid.UUID, candidate_id: uuid.UUID
) -> Report:
    candidate = await get_candidate(session, role_id, candidate_id)
    rubric = await approved_rubric(session, role_id)

    screening = await session.scalar(
        select(Screening)
        .where(
            Screening.candidate_id == candidate.id,
            Screening.rubric_id == rubric.id,
            Screening.status.in_([ScreeningStatus.COMPLETED, ScreeningStatus.INCOMPLETE]),
        )
        .order_by(Screening.created_at.desc())
        .limit(1)
        .options(selectinload(Screening.scores))
    )
    if screening is None:
        raise NoScreeningYet("Screen this candidate against the current rubric first.")

    interview = await session.scalar(
        select(Interview)
        .where(
            Interview.candidate_id == candidate.id,
            Interview.rubric_id == rubric.id,
            Interview.status == InterviewStatus.COMPLETED,
        )
        .order_by(Interview.completed_at.desc())
        .limit(1)
    )

    screening_rows = {
        s.criterion_id: {"score": s.score, "reviewer_score": s.reviewer_score}
        for s in screening.scores
    }
    averages = (interview.summary or {}).get("criterion_averages", {}) if interview else {}
    combined = combine(rubric.content, screening_rows, averages)

    evidence = [
        {"criterion_id": s.criterion_id, "source": "cv", "quote": q}
        for s in screening.scores
        for q in s.evidence
    ]
    if interview:
        evidence += [
            {"criterion_id": t["criterion_id"], "source": "interview", "quote": q}
            for t in interview.turns
            for q in t.get("evidence", [])
        ]

    narrative, error = await writer.write_narrative(
        rubric.content["role_title"], combined["criteria"], evidence
    )

    report = Report(
        candidate_id=candidate.id,
        rubric_id=rubric.id,
        screening_id=screening.id,
        interview_id=interview.id if interview else None,
        overall_score=combined["overall_score"],
        recommendation=(
            Recommendation(combined["recommendation"]) if combined["recommendation"] else None
        ),
        criteria=combined["criteria"],
        narrative=narrative.model_dump() if narrative else None,
        narrative_error=error,
        model=get_settings().agent_model,
    )
    session.add(report)
    await session.commit()
    return report


async def get_report(
    session: AsyncSession, role_id: uuid.UUID, candidate_id: uuid.UUID, report_id: uuid.UUID
) -> Report:
    report = await session.scalar(
        select(Report)
        .join(Candidate, Candidate.id == Report.candidate_id)
        .where(
            Report.id == report_id,
            Report.candidate_id == candidate_id,
            Candidate.role_id == role_id,
        )
    )
    if report is None:
        raise ReportNotFound(f"Report {report_id} not found")
    return report


async def list_reports(
    session: AsyncSession, role_id: uuid.UUID, candidate_id: uuid.UUID
) -> list[Report]:
    await get_candidate(session, role_id, candidate_id)
    result = await session.scalars(
        select(Report).where(Report.candidate_id == candidate_id).order_by(Report.created_at)
    )
    return list(result)


async def decide(
    session: AsyncSession,
    role_id: uuid.UUID,
    candidate_id: uuid.UUID,
    report_id: uuid.UUID,
    decision: ReviewerDecision,
    note: str,
    reviewer_email: str,
) -> Report:
    report = await get_report(session, role_id, candidate_id, report_id)
    report.decision = decision
    report.decision_note = note
    report.decided_at = datetime.now(UTC)
    report.decided_by = reviewer_email
    await session.commit()
    return report

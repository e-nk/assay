import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from assay.db.models import (
    CandidateStatus,
    InterviewStatus,
    Recommendation,
    ReviewerDecision,
    ScreeningStatus,
)


class CandidateCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    email: EmailStr | None = None
    cv_text: str = Field(min_length=200, max_length=30_000)


class ScreeningBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: ScreeningStatus
    overall_score: float | None
    recommendation: Recommendation | None
    created_at: datetime


class InterviewBrief(BaseModel):
    """No progress count: answered turns live in the graph checkpoint until completion."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    status: InterviewStatus
    expires_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime


class ReportBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    overall_score: float | None
    recommendation: Recommendation | None
    decision: ReviewerDecision | None
    decided_at: datetime | None
    created_at: datetime


class CandidateBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str | None
    status: CandidateStatus
    created_at: datetime


class CandidateSummary(CandidateBase):
    """One row of the candidates table: the candidate and their latest activity."""

    latest_screening: ScreeningBrief | None
    latest_interview: InterviewBrief | None
    latest_report: ReportBrief | None


class CandidateRead(CandidateBase):
    cv_text: str

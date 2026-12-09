import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from assay.db.models import Recommendation, ScreeningStatus


class ScreeningScoreRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    criterion_id: str
    score: int | None
    evidence: list[str]
    reasoning: str
    attempts: int
    error: str | None
    reviewer_score: int | None
    reviewer_note: str | None
    reviewed_by: str | None


class ScreeningRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    candidate_id: uuid.UUID
    rubric_id: uuid.UUID
    status: ScreeningStatus
    overall_score: float | None
    recommendation: Recommendation | None
    model: str
    error: str | None
    created_at: datetime
    scores: list[ScreeningScoreRead]


class ScreeningQueued(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    candidate_id: uuid.UUID
    status: ScreeningStatus
    created_at: datetime


class ScoreOverride(BaseModel):
    score: int = Field(ge=1, le=5)
    note: str = Field(min_length=3, max_length=1_000)

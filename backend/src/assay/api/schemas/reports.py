import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from assay.db.models import Recommendation, ReviewerDecision


class ReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    candidate_id: uuid.UUID
    rubric_id: uuid.UUID
    screening_id: uuid.UUID
    interview_id: uuid.UUID | None
    overall_score: float | None
    recommendation: Recommendation | None
    criteria: list[dict[str, Any]]
    narrative: dict[str, Any] | None
    narrative_error: str | None
    model: str
    decision: ReviewerDecision | None
    decision_note: str | None
    decided_at: datetime | None
    created_at: datetime


class DecisionRequest(BaseModel):
    decision: ReviewerDecision
    note: str = Field(min_length=3, max_length=2_000)

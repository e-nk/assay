import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, computed_field

from assay.agents.report.combine import INTERVIEW_WEIGHT, SCREENING_WEIGHT
from assay.agents.report.schemas import ReportNarrative
from assay.db.models import Recommendation, ReviewerDecision


class ReportCriterion(BaseModel):
    """One row built by agents.report.combine.combine()."""

    criterion_id: str
    name: str
    weight: float
    screening: int | None
    screening_overridden: bool
    interview: float | None
    final: float | None


def _weighted(rows: list[ReportCriterion], values: list[float | int | None]) -> float | None:
    if not rows or any(v is None for v in values):
        return None
    return round(sum(r.weight * v for r, v in zip(rows, values, strict=True)), 2)


class ReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    candidate_id: uuid.UUID
    rubric_id: uuid.UUID
    screening_id: uuid.UUID
    interview_id: uuid.UUID | None
    overall_score: float | None
    recommendation: Recommendation | None
    criteria: list[ReportCriterion]
    narrative: ReportNarrative | None
    narrative_error: str | None
    model: str
    decision: ReviewerDecision | None
    decision_note: str | None
    decided_at: datetime | None
    decided_by: str | None
    created_at: datetime

    @computed_field
    @property
    def screening_score(self) -> float | None:
        """Weighted screening score, reviewer overrides included. None if any is missing."""
        return _weighted(self.criteria, [r.screening for r in self.criteria])

    @computed_field
    @property
    def interview_score(self) -> float | None:
        """Weighted interview score. None if any criterion has no interview score."""
        return _weighted(self.criteria, [r.interview for r in self.criteria])

    @computed_field
    @property
    def screening_weight(self) -> float:
        """Share of each criterion's combined score that comes from screening."""
        return SCREENING_WEIGHT

    @computed_field
    @property
    def interview_weight(self) -> float:
        """Share of each criterion's combined score that comes from the interview."""
        return INTERVIEW_WEIGHT


class DecisionRequest(BaseModel):
    decision: ReviewerDecision
    note: str = Field(min_length=3, max_length=2_000)

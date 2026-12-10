import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, computed_field

from assay.db.models import ExampleCVStatus

# A CV written to score top marks should reach at least this on every criterion.
# A criterion below it is worded too vaguely for the screener to recognise strong evidence.
EXPECTED_MIN = 4


class ExampleCVScore(BaseModel):
    criterion_id: str
    score: int | None
    evidence: list[str]
    reasoning: str
    error: str | None


class ExampleCVRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    rubric_id: uuid.UUID
    status: ExampleCVStatus
    cv_text: str | None
    scores: list[ExampleCVScore]
    overall_score: float | None
    model: str
    error: str | None
    created_at: datetime

    @computed_field
    @property
    def weak_criteria(self) -> list[str]:
        """Criteria that scored below EXPECTED_MIN, or not at all, on a completed example."""
        if self.status != ExampleCVStatus.COMPLETED:
            return []
        return [s.criterion_id for s in self.scores if s.score is None or s.score < EXPECTED_MIN]

import enum
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from assay.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, str_enum
from assay.db.models.screening import Recommendation


class ReviewerDecision(enum.StrEnum):
    ADVANCE = "advance"
    HOLD = "hold"
    REJECT = "reject"


class Report(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "reports"

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("candidates.id", ondelete="CASCADE"), index=True
    )
    rubric_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("rubrics.id"))
    screening_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("screenings.id"))
    interview_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("interviews.id", ondelete="SET NULL")
    )
    overall_score: Mapped[float | None] = mapped_column(Float)
    recommendation: Mapped[Recommendation | None] = mapped_column(
        str_enum(Recommendation, "recommendation")
    )
    criteria: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    narrative: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    narrative_error: Mapped[str | None] = mapped_column(Text)
    model: Mapped[str] = mapped_column(String(100))
    decision: Mapped[ReviewerDecision | None] = mapped_column(
        str_enum(ReviewerDecision, "reviewer_decision")
    )
    decision_note: Mapped[str | None] = mapped_column(Text)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    decided_by: Mapped[str | None] = mapped_column(String(320))

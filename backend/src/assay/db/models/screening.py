import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Float, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from assay.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, str_enum

if TYPE_CHECKING:
    from assay.db.models.candidate import Candidate


class ScreeningStatus(enum.StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    INCOMPLETE = "incomplete"
    FAILED = "failed"


class Recommendation(enum.StrEnum):
    ADVANCE = "advance"
    REVIEW = "review"
    DECLINE = "decline"


class Screening(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "screenings"

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("candidates.id", ondelete="CASCADE"), index=True
    )
    rubric_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("rubrics.id"), index=True)
    status: Mapped[ScreeningStatus] = mapped_column(
        str_enum(ScreeningStatus, "screening_status"), default=ScreeningStatus.QUEUED
    )
    overall_score: Mapped[float | None] = mapped_column(Float)
    recommendation: Mapped[Recommendation | None] = mapped_column(
        str_enum(Recommendation, "recommendation")
    )
    model: Mapped[str] = mapped_column(String(100))
    error: Mapped[str | None] = mapped_column(Text)

    candidate: Mapped["Candidate"] = relationship(back_populates="screenings", lazy="raise")
    scores: Mapped[list["ScreeningScore"]] = relationship(
        back_populates="screening",
        lazy="raise",
        order_by="ScreeningScore.criterion_id",
        cascade="all, delete-orphan",
    )


class ScreeningScore(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "screening_scores"
    __table_args__ = (
        UniqueConstraint("screening_id", "criterion_id"),
        CheckConstraint("score BETWEEN 1 AND 5", name="score_range"),
        CheckConstraint("reviewer_score BETWEEN 1 AND 5", name="reviewer_score_range"),
    )

    screening_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("screenings.id", ondelete="CASCADE"))
    criterion_id: Mapped[str] = mapped_column(String(64))
    score: Mapped[int | None]
    evidence: Mapped[list[str]] = mapped_column(JSONB, default=list)
    reasoning: Mapped[str] = mapped_column(Text, default="")
    attempts: Mapped[int] = mapped_column(default=1)
    error: Mapped[str | None] = mapped_column(Text)
    reviewer_score: Mapped[int | None]
    reviewer_note: Mapped[str | None] = mapped_column(Text)
    reviewed_by: Mapped[str | None] = mapped_column(String(320))

    screening: Mapped["Screening"] = relationship(back_populates="scores", lazy="raise")

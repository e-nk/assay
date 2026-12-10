import enum
import uuid
from typing import Any

from sqlalchemy import Float, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from assay.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, str_enum


class ExampleCVStatus(enum.StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ExampleCV(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A fictional, top-scoring CV for one rubric version, and how the screener scored it.

    It shows reviewers what strong evidence looks like. It also tests the rubric:
    a criterion that scores low on a CV written to score high is worded too vaguely.
    """

    __tablename__ = "example_cvs"

    rubric_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("rubrics.id", ondelete="CASCADE"), index=True
    )
    status: Mapped[ExampleCVStatus] = mapped_column(
        str_enum(ExampleCVStatus, "example_cv_status"), default=ExampleCVStatus.QUEUED
    )
    cv_text: Mapped[str | None] = mapped_column(Text)
    scores: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, default=list)
    overall_score: Mapped[float | None] = mapped_column(Float)
    model: Mapped[str] = mapped_column(String(100))
    error: Mapped[str | None] = mapped_column(Text)

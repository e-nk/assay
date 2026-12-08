import enum
from typing import TYPE_CHECKING

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from assay.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, str_enum
from assay.db.models.candidate import Candidate

if TYPE_CHECKING:
    from assay.db.models.rubric import Rubric


class RoleStatus(enum.StrEnum):
    DRAFTING_RUBRIC = "drafting_rubric"
    AWAITING_REVIEW = "awaiting_review"
    RUBRIC_APPROVED = "rubric_approved"
    RUBRIC_FAILED = "rubric_failed"


class Role(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "roles"

    title: Mapped[str] = mapped_column(String(200))
    spec: Mapped[str] = mapped_column(Text)
    status: Mapped[RoleStatus] = mapped_column(
        str_enum(RoleStatus, "role_status"), default=RoleStatus.DRAFTING_RUBRIC
    )

    rubrics: Mapped[list["Rubric"]] = relationship(
        back_populates="role", lazy="raise", order_by="Rubric.version"
    )

    candidates: Mapped[list["Candidate"]] = relationship(
        back_populates="role", lazy="raise", order_by="Candidate.created_at"
    )

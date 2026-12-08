import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from assay.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, str_enum
from assay.db.models.screening import Screening

if TYPE_CHECKING:
    from assay.db.models.role import Role


class CandidateStatus(enum.StrEnum):
    NEW = "new"
    SCREENING = "screening"
    SCREENED = "screened"
    SCREENING_FAILED = "screening_failed"


class Candidate(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "candidates"

    role_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("roles.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str | None] = mapped_column(String(320))
    cv_text: Mapped[str] = mapped_column(Text)
    status: Mapped[CandidateStatus] = mapped_column(
        str_enum(CandidateStatus, "candidate_status"), default=CandidateStatus.NEW
    )

    role: Mapped["Role"] = relationship(back_populates="candidates", lazy="raise")
    screenings: Mapped[list["Screening"]] = relationship(
        back_populates="candidate", lazy="raise", order_by="Screening.created_at"
    )

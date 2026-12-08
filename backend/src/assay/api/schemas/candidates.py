import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from assay.db.models import CandidateStatus


class CandidateCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    email: EmailStr | None = None
    cv_text: str = Field(min_length=200, max_length=30_000)


class CandidateSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str | None
    status: CandidateStatus
    created_at: datetime


class CandidateRead(CandidateSummary):
    cv_text: str

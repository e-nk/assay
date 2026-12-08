import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from assay.db.models import RoleStatus, RubricStatus


class RoleCreate(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    spec: str = Field(min_length=50, max_length=10_000)


class RevisionRequest(BaseModel):
    feedback: str = Field(min_length=5, max_length=2_000)


class RubricRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version: int
    status: RubricStatus
    content: dict[str, Any]
    feedback: str | None
    approved_at: datetime | None
    created_at: datetime


class RoleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    spec: str
    status: RoleStatus
    created_at: datetime
    rubrics: list[RubricRead]

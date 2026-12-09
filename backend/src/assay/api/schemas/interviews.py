import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from assay.db.models import InterviewStatus


class InterviewInvite(BaseModel):
    """Returned once, when the invite is created. The token is never shown again."""

    id: uuid.UUID
    status: InterviewStatus
    expires_at: datetime
    invite_token: str


class InterviewRead(BaseModel):
    """The reviewer's view: everything, including scores."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    candidate_id: uuid.UUID
    rubric_id: uuid.UUID
    screening_id: uuid.UUID | None
    status: InterviewStatus
    expires_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    turns: list[dict[str, Any]]
    summary: dict[str, Any] | None
    created_at: datetime


class CandidateQuestion(BaseModel):
    question: str
    number: int
    planned: int


class CandidateInterviewView(BaseModel):
    """The candidate's view: who it is for, its status and the current question. No scores, ever."""

    status: InterviewStatus
    role_title: str
    candidate_name: str
    question: CandidateQuestion | None


class AnswerRequest(BaseModel):
    question_number: int = Field(ge=1)
    answer: str = Field(min_length=1, max_length=5_000)

# Import every model module here so Alembic can see the tables.
from assay.db.models.candidate import Candidate, CandidateStatus
from assay.db.models.example_cv import ExampleCV, ExampleCVStatus
from assay.db.models.interview import Interview, InterviewStatus
from assay.db.models.question import Question
from assay.db.models.report import Report, ReviewerDecision
from assay.db.models.role import Role, RoleStatus
from assay.db.models.rubric import Rubric, RubricStatus
from assay.db.models.screening import (
    Recommendation,
    Screening,
    ScreeningScore,
    ScreeningStatus,
)

__all__ = [
    "Candidate",
    "CandidateStatus",
    "ExampleCV",
    "ExampleCVStatus",
    "Recommendation",
    "Role",
    "RoleStatus",
    "Rubric",
    "RubricStatus",
    "Screening",
    "ScreeningScore",
    "ScreeningStatus",
    "Question",
    "Interview",
    "InterviewStatus",
    "Report",
    "ReviewerDecision",
]

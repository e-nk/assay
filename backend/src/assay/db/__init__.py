# Import every model module here so Alembic can see the tables.
from assay.db.models.candidate import Candidate, CandidateStatus
from assay.db.models.role import Role, RoleStatus
from assay.db.models.rubric import Rubric, RubricStatus

__all__ = ["Candidate", "CandidateStatus", "Role", "RoleStatus", "Rubric", "RubricStatus"]

from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

Seniority = Literal["junior", "mid", "senior", "lead"]
ShortText = Annotated[str, Field(max_length=160)]


class Criterion(BaseModel):
    id: str = Field(
        pattern=r"^[a-z][a-z0-9_]{2,40}$",
        description="Short snake_case identifier, for example 'python_apis'.",
    )
    name: str = Field(max_length=60, description="Human-readable name of the criterion.")
    description: str = Field(
        max_length=200, description="What this criterion measures, in one sentence."
    )
    weight: float = Field(gt=0, le=1, description="Share of the total score. All weights sum to 1.")
    strong_evidence: list[ShortText] = Field(
        min_length=1,
        max_length=4,
        description=(
            "Concrete things in a CV or interview that would earn the top score. "
            "One short line each."
        ),
    )
    weak_signals: list[ShortText] = Field(
        default_factory=list,
        max_length=3,
        description=(
            "Things that look relevant but should not count as evidence. One short line each."
        ),
    )


class Rubric(BaseModel):
    role_title: str = Field(max_length=100)
    seniority: Seniority
    summary: str = Field(max_length=400, description="Two sentences on what the role needs most.")
    criteria: list[Criterion] = Field(min_length=3, max_length=7)

    @model_validator(mode="after")
    def check_criteria(self) -> "Rubric":
        total = sum(c.weight for c in self.criteria)
        if abs(total - 1.0) > 0.01:
            raise ValueError(f"Criterion weights must sum to 1.0, got {total:.2f}.")
        ids = [c.id for c in self.criteria]
        if len(ids) != len(set(ids)):
            raise ValueError("Criterion ids must be unique.")
        return self

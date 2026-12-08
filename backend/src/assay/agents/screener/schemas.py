from typing import Annotated

from pydantic import BaseModel, Field, model_validator

Quote = Annotated[str, Field(min_length=8, max_length=300)]


class CriterionScore(BaseModel):
    score: int = Field(ge=1, le=5, description="1 to 5, using the scale in the instructions.")
    evidence: list[Quote] = Field(
        max_length=3,
        description="Up to 3 quotes copied word for word from the CV. Empty only if score is 1.",
    )
    reasoning: str = Field(
        max_length=500, description="Two or three sentences linking the evidence to the score."
    )

    @model_validator(mode="after")
    def evidence_required_above_one(self) -> "CriterionScore":
        if self.score > 1 and not self.evidence:
            raise ValueError("A score above 1 needs at least one quote from the CV.")
        return self

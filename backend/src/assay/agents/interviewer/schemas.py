from typing import Annotated

from pydantic import BaseModel, Field, model_validator

Quote = Annotated[str, Field(min_length=8, max_length=300)]


class AnswerAssessment(BaseModel):
    score: int = Field(ge=1, le=5, description="1 to 5, using the scale in the instructions.")
    signals_hit: list[str] = Field(
        max_length=4,
        description="Good signals from the list that the answer clearly shows. Copy them exactly.",
    )
    red_flags_hit: list[str] = Field(
        max_length=3,
        description="Red flags from the list that the answer shows. Copy them exactly.",
    )
    evidence: list[Quote] = Field(
        max_length=3,
        description="Up to 3 quotes copied word for word from the answer. "
        "Empty only if score is 1.",
    )
    note: str = Field(max_length=400, description="One or two sentences for the hiring reviewer.")

    @model_validator(mode="after")
    def evidence_required_above_one(self) -> "AnswerAssessment":
        if self.score > 1 and not self.evidence:
            raise ValueError("A score above 1 needs at least one quote from the answer.")
        return self

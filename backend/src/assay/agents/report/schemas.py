from typing import Annotated

from pydantic import BaseModel, Field

Quote = Annotated[str, Field(min_length=8, max_length=300)]


class ReportPoint(BaseModel):
    text: str = Field(max_length=240, description="One sentence: what the evidence shows.")
    evidence: list[Quote] = Field(
        min_length=1,
        max_length=2,
        description="1 or 2 quotes copied exactly from the evidence list.",
    )


class ReportNarrative(BaseModel):
    summary: str = Field(
        max_length=500, description="Two or three sentences for the hiring manager."
    )
    strengths: list[ReportPoint] = Field(max_length=4)
    concerns: list[ReportPoint] = Field(max_length=4)
    follow_ups: list[str] = Field(
        max_length=3, description="Questions a human interviewer should ask next."
    )

from typing import Annotated

from pydantic import BaseModel, Field

ShortText = Annotated[str, Field(max_length=160)]


class GeneratedQuestion(BaseModel):
    prompt: str = Field(
        min_length=20,
        max_length=300,
        description="The question, as the interviewer would ask it. Open-ended, one question only.",
    )
    good_signals: list[ShortText] = Field(
        min_length=2,
        max_length=4,
        description=(
            "Between 2 and 4 concrete things a strong answer includes. One short line each."
        ),
    )
    red_flags: list[ShortText] = Field(
        min_length=1,
        max_length=3,
        description="Between 1 and 3 concrete warning signs in a weak answer. One short line each.",
    )


class QuestionBatch(BaseModel):
    questions: list[GeneratedQuestion] = Field(min_length=5, max_length=5)


class QuestionSeed(GeneratedQuestion):
    """One line of questions.jsonl: a generated question plus where it belongs."""

    topic: str = Field(pattern=r"^[a-z][a-z0-9_]{2,40}$")
    difficulty: int = Field(ge=1, le=3)

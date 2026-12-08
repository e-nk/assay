import asyncio

from assay.agents.models import get_agent_model
from assay.agents.questions.prompts import DIFFICULTY, TOPICS, build_generation_messages
from assay.agents.questions.schemas import QuestionBatch, QuestionSeed


async def generate_all(
    existing: list[QuestionSeed], concurrency: int = 5
) -> tuple[list[QuestionSeed], list[str]]:
    """Generate every (topic, difficulty) batch not already in `existing`.

    Returns all questions (existing plus new) and a list of batches that failed.
    """
    model = (
        get_agent_model()
        .with_structured_output(QuestionBatch, method="json_schema")
        .with_retry(stop_after_attempt=3)
    )
    limit = asyncio.Semaphore(concurrency)

    done = {(q.topic, q.difficulty) for q in existing}
    todo = [(t, d) for t in TOPICS for d in DIFFICULTY if (t, d) not in done]

    async def one_batch(topic: str, difficulty: int) -> list[QuestionSeed]:
        async with limit:
            batch = await model.ainvoke(build_generation_messages(topic, difficulty))
        return [
            QuestionSeed(topic=topic, difficulty=difficulty, **q.model_dump())
            for q in batch.questions
        ]

    results = await asyncio.gather(*(one_batch(t, d) for t, d in todo), return_exceptions=True)

    questions = list(existing)
    failed: list[str] = []
    for (topic, difficulty), result in zip(todo, results, strict=True):
        if isinstance(result, BaseException):
            failed.append(f"{topic} / {difficulty}: {type(result).__name__}")
        else:
            questions.extend(result)

    unique: dict[str, QuestionSeed] = {}
    for question in questions:
        unique.setdefault(question.prompt.casefold(), question)
    ordered = sorted(unique.values(), key=lambda q: (q.topic, q.difficulty, q.prompt))
    return ordered, failed

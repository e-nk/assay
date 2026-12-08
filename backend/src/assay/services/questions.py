from dataclasses import dataclass

from langchain_core.embeddings import Embeddings
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from assay.agents.questions.bank import embedding_text
from assay.agents.questions.schemas import QuestionSeed
from assay.db.models import Question

EMBED_BATCH = 64


@dataclass(frozen=True)
class SeedReport:
    inserted: int
    embedded: int
    skipped: int


async def seed_questions(
    session: AsyncSession, embeddings: Embeddings, rows: list[QuestionSeed]
) -> SeedReport:
    existing = set(await session.scalars(select(Question.prompt)))
    new_rows = [r for r in rows if r.prompt not in existing]
    session.add_all(Question(**r.model_dump()) for r in new_rows)
    await session.commit()

    missing = list(await session.scalars(select(Question).where(Question.embedding.is_(None))))
    for start in range(0, len(missing), EMBED_BATCH):
        batch = missing[start : start + EMBED_BATCH]
        texts = [embedding_text(q.topic, q.prompt, q.good_signals) for q in batch]
        vectors = await embeddings.aembed_documents(texts)
        for question, vector in zip(batch, vectors, strict=True):
            question.embedding = vector
        await session.commit()

    return SeedReport(
        inserted=len(new_rows), embedded=len(missing), skipped=len(rows) - len(new_rows)
    )

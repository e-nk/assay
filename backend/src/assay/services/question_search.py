import uuid
from collections.abc import Collection
from dataclasses import dataclass
from typing import Literal

from langchain_core.embeddings import Embeddings
from sqlalchemy import Text, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from assay.db.models import Question

RRF_K = 60
CANDIDATES = 20
Mode = Literal["vector", "keyword", "hybrid"]


@dataclass(frozen=True)
class SearchHit:
    question: Question
    score: float
    vector_rank: int | None
    keyword_rank: int | None


def _filters(difficulty: int | None, exclude_ids: Collection[uuid.UUID]) -> list:
    conditions = []
    if difficulty is not None:
        conditions.append(Question.difficulty == difficulty)
    if exclude_ids:
        conditions.append(Question.id.not_in(exclude_ids))
    return conditions


def _any_word_query(text: str):
    """Full-text query matching ANY of the words, not all of them."""
    all_words = cast(func.plainto_tsquery("english", text), Text)
    return func.to_tsquery("english", func.replace(all_words, "&", "|"))


async def vector_ranked(
    session: AsyncSession, query_vector: list[float], filters: list, limit: int
) -> list[Question]:
    result = await session.scalars(
        select(Question)
        .where(Question.embedding.is_not(None), *filters)
        .order_by(Question.embedding.cosine_distance(query_vector))
        .limit(limit)
    )
    return list(result)


async def keyword_ranked(
    session: AsyncSession, text: str, filters: list, limit: int
) -> list[Question]:
    query = _any_word_query(text)
    result = await session.scalars(
        select(Question)
        .where(Question.search_vector.op("@@")(query), *filters)
        .order_by(func.ts_rank_cd(Question.search_vector, query).desc())
        .limit(limit)
    )
    return list(result)


def fuse(vector: list[Question], keyword: list[Question], limit: int) -> list[SearchHit]:
    """Reciprocal Rank Fusion: merge two ranked lists by rank, not by score."""
    scores: dict[uuid.UUID, float] = {}
    questions: dict[uuid.UUID, Question] = {}
    vector_ranks: dict[uuid.UUID, int] = {}
    keyword_ranks: dict[uuid.UUID, int] = {}

    for ranking, ranks in ((vector, vector_ranks), (keyword, keyword_ranks)):
        for rank, question in enumerate(ranking, start=1):
            questions[question.id] = question
            ranks[question.id] = rank
            scores[question.id] = scores.get(question.id, 0.0) + 1 / (RRF_K + rank)

    best = sorted(scores, key=lambda qid: scores[qid], reverse=True)[:limit]
    return [
        SearchHit(
            question=questions[qid],
            score=round(scores[qid], 5),
            vector_rank=vector_ranks.get(qid),
            keyword_rank=keyword_ranks.get(qid),
        )
        for qid in best
    ]


async def search_questions(
    session: AsyncSession,
    embeddings: Embeddings,
    text: str,
    *,
    difficulty: int | None = None,
    exclude_ids: Collection[uuid.UUID] = (),
    limit: int = 5,
    mode: Mode = "hybrid",
) -> list[SearchHit]:
    filters = _filters(difficulty, exclude_ids)
    vector: list[Question] = []
    keyword: list[Question] = []
    if mode in ("vector", "hybrid"):
        query_vector = await embeddings.aembed_query(text)
        vector = await vector_ranked(session, query_vector, filters, CANDIDATES)
    if mode in ("keyword", "hybrid"):
        keyword = await keyword_ranked(session, text, filters, CANDIDATES)
    return fuse(vector, keyword, limit)

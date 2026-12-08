import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from langchain_core.embeddings import Embeddings
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from assay.db.models import Question
from assay.services.question_search import search_questions

K = 5


@dataclass(frozen=True)
class LabelledQuery:
    query: str
    relevant_topics: frozenset[str]


@dataclass(frozen=True)
class Metrics:
    precision: float
    hit_rate: float
    mrr: float


def load_queries(path: Path) -> list[LabelledQuery]:
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    return [LabelledQuery(r["query"], frozenset(r["relevant_topics"])) for r in rows]


def score_rankings(rankings: list[list[str]], labels: list[frozenset[str]]) -> Metrics:
    """Each ranking is the topics of the returned questions, best first."""
    precisions, hits, reciprocal_ranks = [], [], []
    for topics, relevant in zip(rankings, labels, strict=True):
        top = topics[:K]
        flags = [t in relevant for t in top]
        precisions.append(sum(flags) / K)
        hits.append(1.0 if any(flags) else 0.0)
        first = next((i for i, ok in enumerate(flags, start=1) if ok), None)
        reciprocal_ranks.append(1 / first if first else 0.0)
    n = len(rankings)
    return Metrics(
        precision=round(sum(precisions) / n, 3),
        hit_rate=round(sum(hits) / n, 3),
        mrr=round(sum(reciprocal_ranks) / n, 3),
    )


async def _search_topics(session, embeddings, queries, mode) -> list[list[str]]:
    rankings = []
    for item in queries:
        hits = await search_questions(session, embeddings, item.query, limit=K, mode=mode)
        rankings.append([h.question.topic for h in hits])
    return rankings


async def _prompt_only_topics(session, embeddings, queries) -> list[list[str]]:
    """Vector search as if we had embedded the prompt alone, computed in memory."""
    questions = list(await session.scalars(select(Question)))
    docs = np.array(await embeddings.aembed_documents([q.prompt for q in questions]))
    docs /= np.linalg.norm(docs, axis=1, keepdims=True)
    rankings = []
    for item in queries:
        query = np.array(await embeddings.aembed_query(item.query))
        query /= np.linalg.norm(query)
        best = np.argsort(-(docs @ query))[:K]
        rankings.append([questions[i].topic for i in best])
    return rankings


async def evaluate(
    session: AsyncSession, embeddings: Embeddings, queries: list[LabelledQuery]
) -> dict[str, Metrics]:
    labels = [q.relevant_topics for q in queries]
    results = {
        mode: score_rankings(await _search_topics(session, embeddings, queries, mode), labels)
        for mode in ("keyword", "vector", "hybrid")
    }
    prompt_only = await _prompt_only_topics(session, embeddings, queries)
    results["vector, prompt only"] = score_rankings(prompt_only, labels)
    return results

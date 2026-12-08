import uuid

import pytest
from langchain_core.embeddings import Embeddings
from sqlalchemy.ext.asyncio import AsyncSession

from assay.agents.embeddings import EMBEDDING_DIMENSIONS
from assay.db.models import Question
from assay.evals.retrieval import score_rankings
from assay.services.question_search import fuse, search_questions


def unit_vector(position: int) -> list[float]:
    vector = [0.0] * EMBEDDING_DIMENSIONS
    vector[position] = 1.0
    return vector


class FixedEmbeddings(Embeddings):
    """Embeds every query as the same vector, so the test controls what is 'nearest'."""

    def __init__(self, vector: list[float]):
        self.vector = vector

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.vector for _ in texts]

    def embed_query(self, text: str) -> list[float]:
        return self.vector


@pytest.fixture
async def questions(db_session: AsyncSession) -> dict[str, Question]:
    rows = {
        "slow_query": Question(
            topic="databases",
            difficulty=2,
            prompt="How would you find a slow query in Postgres?",
            embedding=unit_vector(0),
        ),
        "index_basics": Question(
            topic="databases",
            difficulty=1,
            prompt="What does a database index do?",
            embedding=unit_vector(0),
        ),
        "pagination": Question(
            topic="api_design",
            difficulty=2,
            prompt="How do you paginate a REST API?",
            embedding=unit_vector(1),
        ),
    }
    db_session.add_all(rows.values())
    await db_session.commit()
    return rows


# --- Fusion -------------------------------------------------------------------


def test_fusion_rewards_agreement():
    a, b, c = (Question(id=uuid.uuid4(), topic="t", difficulty=1, prompt=p) for p in "abc")

    hits = fuse(vector=[a, b], keyword=[c, a], limit=3)

    assert hits[0].question is a  # ranked by both searches
    assert (hits[0].vector_rank, hits[0].keyword_rank) == (1, 2)
    assert {h.question.prompt for h in hits} == {"a", "b", "c"}


# --- Search against the database -------------------------------------------------


async def test_keyword_search_matches_any_word(db_session, questions):
    hits = await search_questions(
        db_session,
        FixedEmbeddings(unit_vector(0)),
        "slow queries or pagination, whatever you know",
        mode="keyword",
    )

    assert {h.question.topic for h in hits} == {"databases", "api_design"}


async def test_vector_search_respects_difficulty_and_exclusions(db_session, questions):
    embeddings = FixedEmbeddings(unit_vector(0))

    at_level_two = await search_questions(
        db_session, embeddings, "database work", difficulty=2, mode="vector"
    )
    excluded = await search_questions(
        db_session,
        embeddings,
        "database work",
        exclude_ids={questions["slow_query"].id},
        mode="vector",
    )

    assert at_level_two[0].question.prompt == questions["slow_query"].prompt
    assert questions["index_basics"].prompt not in {h.question.prompt for h in at_level_two}
    assert questions["slow_query"].prompt not in {h.question.prompt for h in excluded}


# --- Metrics --------------------------------------------------------------------


def test_metrics():
    rankings = [
        ["databases", "testing", "databases", "testing", "testing"],  # first hit at rank 1
        ["testing", "testing", "security", "testing", "testing"],  # first hit at rank 3
        ["testing", "testing", "testing", "testing", "testing"],  # no hit
    ]
    labels = [frozenset({"databases"}), frozenset({"security"}), frozenset({"databases"})]

    m = score_rankings(rankings, labels)

    assert m.precision == round((2 / 5 + 1 / 5 + 0) / 3, 3)
    assert m.hit_rate == round(2 / 3, 3)
    assert m.mrr == round((1 + 1 / 3 + 0) / 3, 3)

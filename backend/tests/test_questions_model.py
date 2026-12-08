from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from assay.agents.embeddings import EMBEDDING_DIMENSIONS
from assay.db.models import Question


def unit_vector(position: int) -> list[float]:
    """A vector pointing along one axis. Two of these at different positions are unrelated."""
    vector = [0.0] * EMBEDDING_DIMENSIONS
    vector[position] = 1.0
    return vector


async def add_questions(db_session: AsyncSession) -> None:
    db_session.add_all(
        [
            Question(
                topic="databases",
                difficulty=2,
                prompt="How would you find a slow query in Postgres?",
                embedding=unit_vector(0),
            ),
            Question(
                topic="api_design",
                difficulty=1,
                prompt="How do you paginate a REST API?",
                embedding=unit_vector(1),
            ),
        ]
    )
    await db_session.commit()


async def test_nearest_vector_wins(db_session: AsyncSession):
    await add_questions(db_session)

    nearest = await db_session.scalar(
        select(Question).order_by(Question.embedding.cosine_distance(unit_vector(0))).limit(1)
    )

    assert nearest.topic == "databases"


async def test_full_text_matches_word_stems(db_session: AsyncSession):
    await add_questions(db_session)

    query = func.plainto_tsquery("english", "slow queries")
    matches = await db_session.scalars(
        select(Question).where(Question.search_vector.op("@@")(query))
    )

    assert [q.topic for q in matches] == ["databases"]

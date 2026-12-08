import json

import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from assay.agents.embeddings import EMBEDDING_DIMENSIONS
from assay.agents.questions.bank import load_question_file
from assay.agents.questions.schemas import QuestionSeed
from assay.db.models import Question
from assay.services.questions import SeedReport, seed_questions


def make_seed(prompt: str, difficulty: int = 2) -> QuestionSeed:
    return QuestionSeed(
        topic="databases",
        difficulty=difficulty,
        prompt=prompt,
        good_signals=["Uses EXPLAIN ANALYZE", "Checks the indexes"],
        red_flags=["Guesses without measuring"],
    )


@pytest.fixture
def embeddings() -> DeterministicFakeEmbedding:
    return DeterministicFakeEmbedding(size=EMBEDDING_DIMENSIONS)


async def count_unembedded(db_session: AsyncSession) -> int:
    return await db_session.scalar(
        select(func.count()).select_from(Question).where(Question.embedding.is_(None))
    )


async def test_seeding_inserts_and_embeds(db_session, embeddings):
    rows = [make_seed("How would you find a slow query?"), make_seed("How do you choose indexes?")]

    report = await seed_questions(db_session, embeddings, rows)

    assert report == SeedReport(inserted=2, embedded=2, skipped=0)
    assert await count_unembedded(db_session) == 0


async def test_seeding_twice_changes_nothing(db_session, embeddings):
    rows = [make_seed("How would you find a slow query?")]
    await seed_questions(db_session, embeddings, rows)

    report = await seed_questions(db_session, embeddings, rows)

    assert report == SeedReport(inserted=0, embedded=0, skipped=1)


async def test_seeding_resumes_missing_embeddings(db_session, embeddings):
    db_session.add(Question(topic="databases", difficulty=1, prompt="What does an index do?"))
    await db_session.commit()

    report = await seed_questions(db_session, embeddings, [])

    assert report.embedded == 1
    assert await count_unembedded(db_session) == 0


def test_loader_names_the_bad_line(tmp_path):
    path = tmp_path / "questions.jsonl"
    good = make_seed("How would you find a slow query?").model_dump()
    bad = {**good, "prompt": "How do you choose indexes?", "difficulty": 7}
    path.write_text(json.dumps(good) + "\n" + json.dumps(bad) + "\n")

    with pytest.raises(ValueError, match=r"questions.jsonl:2"):
        load_question_file(path)


def test_loader_rejects_duplicate_prompts(tmp_path):
    path = tmp_path / "questions.jsonl"
    row = json.dumps(make_seed("How would you find a slow query?").model_dump())
    path.write_text(row + "\n" + row + "\n")

    with pytest.raises(ValueError, match="Duplicate prompt"):
        load_question_file(path)

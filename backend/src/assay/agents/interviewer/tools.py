import uuid
from typing import Any

from assay.agents.embeddings import get_embeddings
from assay.db.session import SessionLocal
from assay.services.question_search import search_questions


async def pick_question(
    text: str, difficulty: int, exclude_ids: list[str]
) -> dict[str, Any] | None:
    """Find the best unasked question for a criterion, preferring the requested difficulty."""
    excluded = [uuid.UUID(i) for i in exclude_ids]
    embeddings = get_embeddings()
    async with SessionLocal() as session:
        hits = await search_questions(
            session, embeddings, text, difficulty=difficulty, exclude_ids=excluded, limit=1
        )
        if not hits:
            hits = await search_questions(session, embeddings, text, exclude_ids=excluded, limit=1)
    if not hits:
        return None
    q = hits[0].question
    return {
        "id": str(q.id),
        "prompt": q.prompt,
        "difficulty": q.difficulty,
        "good_signals": q.good_signals,
        "red_flags": q.red_flags,
    }

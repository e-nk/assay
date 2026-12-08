from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import CheckConstraint, Computed, Index, String, Text
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column

from assay.agents.embeddings import EMBEDDING_DIMENSIONS
from assay.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Question(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "questions"
    __table_args__ = (
        CheckConstraint("difficulty BETWEEN 1 AND 3", name="difficulty_range"),
        Index(
            "ix_questions_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_with={"m": 16, "ef_construction": 64},
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        Index("ix_questions_search_gin", "search_vector", postgresql_using="gin"),
    )

    topic: Mapped[str] = mapped_column(String(100), index=True)
    difficulty: Mapped[int]
    prompt: Mapped[str] = mapped_column(Text, unique=True)
    good_signals: Mapped[list[str]] = mapped_column(JSONB, default=list)
    red_flags: Mapped[list[str]] = mapped_column(JSONB, default=list)
    embedding: Mapped[Any] = mapped_column(Vector(EMBEDDING_DIMENSIONS), nullable=True)
    search_vector: Mapped[Any] = mapped_column(
        TSVECTOR,
        Computed("to_tsvector('english', topic || ' ' || prompt)", persisted=True),
    )

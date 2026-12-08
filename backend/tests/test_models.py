import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, InvalidRequestError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from assay.db.models import Role, RoleStatus, Rubric, RubricStatus

RUBRIC_CONTENT = {"role_title": "Backend Engineer", "criteria": [{"id": "python_apis"}]}


async def test_role_and_rubric_round_trip(db_session: AsyncSession):
    role = Role(title="Backend Engineer", spec="Build APIs.")
    db_session.add_all([role, Rubric(role=role, version=1, content=RUBRIC_CONTENT)])
    await db_session.commit()
    db_session.expunge_all()  # forget cached objects so the next read hits the database

    loaded = await db_session.scalar(
        select(Role).where(Role.id == role.id).options(selectinload(Role.rubrics))
    )

    assert loaded.status == RoleStatus.DRAFTING_RUBRIC
    assert loaded.created_at is not None
    assert loaded.rubrics[0].status == RubricStatus.PROPOSED
    assert loaded.rubrics[0].content == RUBRIC_CONTENT


async def test_rubric_versions_are_unique_per_role(db_session: AsyncSession):
    role = Role(title="Backend Engineer", spec="Build APIs.")
    db_session.add_all(
        [
            role,
            Rubric(role=role, version=1, content=RUBRIC_CONTENT),
            Rubric(role=role, version=1, content=RUBRIC_CONTENT),
        ]
    )
    with pytest.raises(IntegrityError):
        await db_session.flush()


async def test_relationships_never_load_by_accident(db_session: AsyncSession):
    role = Role(title="Backend Engineer", spec="Build APIs.")
    db_session.add(role)
    await db_session.commit()
    db_session.expunge_all()

    loaded = await db_session.get(Role, role.id)
    with pytest.raises(InvalidRequestError):
        _ = loaded.rubrics

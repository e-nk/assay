import uuid

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from assay.db.models import Role

CV_TEXT = "Backend developer with five years of Python, FastAPI and Postgres. " * 5


@pytest.fixture
async def role(db_session: AsyncSession) -> Role:
    role = Role(title="Backend Engineer", spec="A backend role. " * 5)
    db_session.add(role)
    await db_session.commit()
    return role


async def add(client: AsyncClient, role_id, **overrides) -> dict:
    payload = {"name": "Amina Otieno", "email": "amina@example.com", "cv_text": CV_TEXT}
    payload.update(overrides)
    response = await client.post(f"/api/roles/{role_id}/candidates", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


async def test_add_candidate(client, role):
    candidate = await add(client, role.id)

    assert candidate["status"] == "new"
    assert candidate["cv_text"] == CV_TEXT


async def test_list_hides_cv_text(client, role):
    await add(client, role.id)
    await add(client, role.id, name="Ben Ochieng", email=None)

    response = await client.get(f"/api/roles/{role.id}/candidates")
    body = response.json()

    assert [c["name"] for c in body] == ["Amina Otieno", "Ben Ochieng"]
    assert all("cv_text" not in c for c in body)


async def test_candidate_is_scoped_to_its_role(client, role, db_session):
    other_role = Role(title="Data Engineer", spec="A data role. " * 5)
    db_session.add(other_role)
    await db_session.commit()
    candidate = await add(client, role.id)

    response = await client.get(f"/api/roles/{other_role.id}/candidates/{candidate['id']}")

    assert response.status_code == 404


async def test_unknown_role_returns_404(client):
    response = await client.get(f"/api/roles/{uuid.uuid4()}/candidates")

    assert response.status_code == 404
    assert "not found" in response.json()["detail"]


async def test_short_cv_is_rejected(client, role):
    response = await client.post(
        f"/api/roles/{role.id}/candidates", json={"name": "Amina", "cv_text": "Too short"}
    )

    assert response.status_code == 422


async def test_invalid_email_is_rejected(client, role):
    response = await client.post(
        f"/api/roles/{role.id}/candidates",
        json={"name": "Amina", "email": "not-an-email", "cv_text": CV_TEXT},
    )

    assert response.status_code == 422

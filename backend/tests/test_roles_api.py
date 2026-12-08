import uuid

from httpx import AsyncClient

SPEC = "Senior backend engineer for a payments team. FastAPI, Postgres, on-call experience."


async def create_role(client: AsyncClient) -> dict:
    response = await client.post("/api/roles", json={"title": "Backend Engineer", "spec": SPEC})
    assert response.status_code == 201
    return response.json()


async def test_create_role_drafts_rubric_for_review(client, fake_rubric_graph):
    role = await create_role(client)

    assert role["status"] == "awaiting_review"
    assert [(r["version"], r["status"]) for r in role["rubrics"]] == [(1, "proposed")]


async def test_approve_rubric(client, fake_rubric_graph):
    role = await create_role(client)

    response = await client.post(f"/api/roles/{role['id']}/rubric/approve")
    body = response.json()

    assert response.status_code == 200
    assert body["status"] == "rubric_approved"
    assert body["rubrics"][0]["status"] == "approved"
    assert body["rubrics"][0]["approved_at"] is not None


async def test_revise_rubric_creates_new_version(client, fake_rubric_graph):
    role = await create_role(client)

    response = await client.post(
        f"/api/roles/{role['id']}/rubric/revise", json={"feedback": "Add a ledger criterion"}
    )
    body = response.json()

    assert body["status"] == "awaiting_review"
    assert [(r["version"], r["status"]) for r in body["rubrics"]] == [
        (1, "superseded"),
        (2, "proposed"),
    ]
    assert body["rubrics"][0]["feedback"] == "Add a ledger criterion"


async def test_cannot_approve_twice(client, fake_rubric_graph):
    role = await create_role(client)
    await client.post(f"/api/roles/{role['id']}/rubric/approve")

    response = await client.post(f"/api/roles/{role['id']}/rubric/approve")

    assert response.status_code == 409


async def test_unknown_role_returns_404(client):
    response = await client.get(f"/api/roles/{uuid.uuid4()}")

    assert response.status_code == 404


async def test_short_spec_is_rejected(client, fake_rubric_graph):
    response = await client.post("/api/roles", json={"title": "Backend", "spec": "Too short"})

    assert response.status_code == 422

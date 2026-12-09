import uuid

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from assay.db.models import Candidate, CandidateStatus, Role

SPEC = "Senior backend engineer for a payments team. FastAPI, Postgres, on-call experience."
CV = "Built payment APIs in Python and Postgres. " * 10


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


async def test_list_roles_counts_candidates_and_rubric_versions(
    client, fake_rubric_graph, db_session: AsyncSession
):
    created = await create_role(client)
    await client.post(
        f"/api/roles/{created['id']}/rubric/revise", json={"feedback": "Add a ledger criterion"}
    )
    role_id = uuid.UUID(created["id"])
    db_session.add_all(
        [
            Candidate(
                role_id=role_id, name="Amina Otieno", cv_text=CV, status=CandidateStatus.SCREENED
            ),
            Candidate(
                role_id=role_id, name="Ben Ochieng", cv_text=CV, status=CandidateStatus.SCREENED
            ),
            Candidate(role_id=role_id, name="Chao Li", cv_text=CV, status=CandidateStatus.NEW),
        ]
    )
    await db_session.commit()

    body = (await client.get("/api/roles")).json()

    row = next(r for r in body if r["id"] == created["id"])
    assert row["rubric_version"] == 2
    assert row["candidate_count"] == 3
    assert row["screened_count"] == 2


async def test_list_roles_with_no_rubric_or_candidates(client, db_session: AsyncSession):
    role = Role(title="Platform SRE", spec="A platform role. " * 5)
    db_session.add(role)
    await db_session.commit()

    body = (await client.get("/api/roles")).json()

    row = next(r for r in body if r["id"] == str(role.id))
    assert row["rubric_version"] is None
    assert row["candidate_count"] == 0
    assert row["screened_count"] == 0

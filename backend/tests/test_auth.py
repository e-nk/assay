import uuid
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from pydantic import SecretStr

from assay.api.deps import TOKEN_AUDIENCE, TOKEN_ISSUER, get_reviewer
from assay.core.config import get_settings

SECRET = "test-secret-at-least-32-bytes-long-xx"


@pytest.fixture
def real_auth(app, monkeypatch):
    settings = get_settings()
    monkeypatch.setattr(settings, "reviewer_token_secret", SecretStr(SECRET))
    monkeypatch.setattr(settings, "reviewer_emails", ["reviewer@test.dev"])
    app.dependency_overrides.pop(get_reviewer, None)


def token(email="reviewer@test.dev", secret=SECRET, minutes=5) -> dict:
    now = datetime.now(UTC)
    claims = {
        "email": email,
        "iss": TOKEN_ISSUER,
        "aud": TOKEN_AUDIENCE,
        "iat": now,
        "exp": now + timedelta(minutes=minutes),
    }
    return {"Authorization": f"Bearer {jwt.encode(claims, secret, algorithm='HS256')}"}


ROLE_URL = f"/api/roles/{uuid.uuid4()}"


async def test_no_token_is_401(client, real_auth):
    assert (await client.get(ROLE_URL)).status_code == 401


async def test_wrong_secret_is_401(client, real_auth):
    response = await client.get(
        ROLE_URL, headers=token(secret="another-secret-of-32-bytes-or-more")
    )
    assert response.status_code == 401


async def test_expired_token_is_401(client, real_auth):
    assert (await client.get(ROLE_URL, headers=token(minutes=-1))).status_code == 401


async def test_unknown_email_is_403(client, real_auth):
    response = await client.get(ROLE_URL, headers=token(email="stranger@test.dev"))
    assert response.status_code == 403


async def test_valid_reviewer_gets_through(client, real_auth):
    # 404 means auth passed and the route ran: the role just doesn't exist
    assert (await client.get(ROLE_URL, headers=token())).status_code == 404


async def test_health_stays_public(client, real_auth):
    assert (await client.get("/api/health")).status_code == 200

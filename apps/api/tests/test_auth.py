"""Tests for authentication: sign-up, login, tokens, and which endpoints are protected."""

from datetime import timedelta

import jwt
import pytest
from httpx import AsyncClient
from sqlalchemy import select

from app.config import settings
from app.models import User
from app.security import create_access_token
from tests.conftest import TEST_USER, TestSessionLocal, event_payload, login

# ---------------------------------------------------------------------------
# Sign-up
# ---------------------------------------------------------------------------


async def test_register_returns_201_without_password(client: AsyncClient) -> None:
    response = await client.post("/auth/register", json=TEST_USER)

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == TEST_USER["email"]
    assert "password" not in body and "hashed_password" not in body


async def test_password_is_stored_hashed(client: AsyncClient) -> None:
    await client.post("/auth/register", json=TEST_USER)

    async with TestSessionLocal() as session:
        user = await session.scalar(select(User).where(User.email == TEST_USER["email"]))
    assert user is not None
    assert user.hashed_password != TEST_USER["password"]
    assert user.hashed_password.startswith("$argon2")


async def test_register_duplicate_email_returns_409(client: AsyncClient) -> None:
    await client.post("/auth/register", json=TEST_USER)

    response = await client.post(
        "/auth/register", json={**TEST_USER, "email": TEST_USER["email"].upper()}
    )

    assert response.status_code == 409


@pytest.mark.parametrize(
    "overrides",
    [{"email": "not-an-email"}, {"password": "short"}, {"full_name": ""}],
)
async def test_register_rejects_invalid_data(client: AsyncClient, overrides: dict) -> None:
    response = await client.post("/auth/register", json={**TEST_USER, **overrides})

    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------


async def test_login_returns_bearer_token(client: AsyncClient) -> None:
    await client.post("/auth/register", json=TEST_USER)

    response = await client.post(
        "/auth/login",
        data={"username": TEST_USER["email"], "password": TEST_USER["password"]},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"].count(".") == 2  # header.payload.signature


async def test_login_email_is_case_insensitive(client: AsyncClient) -> None:
    await client.post("/auth/register", json=TEST_USER)

    token = await login(client, "  TESTER@Acme.com ", TEST_USER["password"])

    assert token


@pytest.mark.parametrize(
    ("email", "password"),
    [(TEST_USER["email"], "wrong-password"), ("nobody@acme.com", TEST_USER["password"])],
)
async def test_bad_credentials_return_401_with_same_message(
    client: AsyncClient, email: str, password: str
) -> None:
    await client.post("/auth/register", json=TEST_USER)

    response = await client.post("/auth/login", data={"username": email, "password": password})

    assert response.status_code == 401
    # Same message either way, so the API never reveals which emails exist.
    assert response.json() == {"detail": "Incorrect email or password"}
    assert response.headers["www-authenticate"] == "Bearer"


async def test_me_returns_current_user(auth_client: AsyncClient) -> None:
    response = await auth_client.get("/auth/me")

    assert response.status_code == 200
    assert response.json()["email"] == TEST_USER["email"]


# ---------------------------------------------------------------------------
# Protected vs public endpoints
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("method", "url"),
    [
        ("POST", "/events"),
        ("PUT", "/events/1"),
        ("DELETE", "/events/1"),
        ("GET", "/auth/me"),
    ],
)
async def test_protected_endpoints_require_a_token(
    client: AsyncClient, method: str, url: str
) -> None:
    response = await client.request(method, url, json=event_payload())

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


async def test_reading_and_registering_stay_public(client: AsyncClient, make_event) -> None:
    event = await make_event()

    assert (await client.get("/events")).status_code == 200
    assert (await client.get(f"/events/{event['id']}")).status_code == 200
    registration = await client.post(
        f"/events/{event['id']}/registrations",
        json={"employee_name": "Guest", "employee_email": "guest@acme.com"},
    )
    assert registration.status_code == 201
    assert (await client.get(f"/events/{event['id']}/registrations")).status_code == 200


async def test_logged_in_user_can_create_update_delete(auth_client: AsyncClient) -> None:
    created = await auth_client.post("/events", json=event_payload())
    url = f"/events/{created.json()['id']}"

    assert created.status_code == 201
    assert (await auth_client.put(url, json=event_payload(title="New"))).status_code == 200
    assert (await auth_client.delete(url)).status_code == 204


# ---------------------------------------------------------------------------
# Bad tokens
# ---------------------------------------------------------------------------


def bearer(token: str) -> dict[str, str]:
    """Authorization header for a token."""
    return {"Authorization": f"Bearer {token}"}


async def test_expired_token_returns_401(client: AsyncClient, auth_client: AsyncClient) -> None:
    me = (await auth_client.get("/auth/me")).json()
    expired = create_access_token(str(me["id"]), expires_delta=timedelta(minutes=-1))

    response = await client.post("/events", json=event_payload(), headers=bearer(expired))

    assert response.status_code == 401


async def test_tampered_token_returns_401(client: AsyncClient, auth_client: AsyncClient) -> None:
    me = (await auth_client.get("/auth/me")).json()
    header, payload, signature = create_access_token(str(me["id"])).split(".")
    # Keep the payload, forge the signature (flip its first character).
    forged = ".".join([header, payload, ("A" if signature[0] != "A" else "B") + signature[1:]])

    response = await client.post("/events", json=event_payload(), headers=bearer(forged))

    assert response.status_code == 401


async def test_token_signed_with_another_key_returns_401(client: AsyncClient) -> None:
    fake = jwt.encode({"sub": "1", "exp": 9_999_999_999}, "x" * 32, algorithm="HS256")

    response = await client.post("/events", json=event_payload(), headers=bearer(fake))

    assert response.status_code == 401


async def test_unsigned_alg_none_token_returns_401(client: AsyncClient) -> None:
    unsigned = jwt.encode({"sub": "1", "exp": 9_999_999_999}, None, algorithm="none")

    response = await client.post("/events", json=event_payload(), headers=bearer(unsigned))

    assert response.status_code == 401


async def test_token_for_deleted_user_returns_401(client: AsyncClient) -> None:
    ghost = jwt.encode(
        {"sub": "999999", "exp": 9_999_999_999},
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )

    response = await client.get("/auth/me", headers=bearer(ghost))

    assert response.status_code == 401

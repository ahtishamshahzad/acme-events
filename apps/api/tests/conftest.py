"""Shared pytest fixtures: an isolated test database and an async HTTP client.

How isolation works:

1. Tests use ``TEST_DATABASE_URL`` (``acme_events_test``), never the real database.
2. Once per test run, every table is dropped and re-created from the current models.
3. After every test, all tables are truncated, so each test starts from empty tables.
4. The app's ``get_db`` dependency is overridden to hand out sessions on the test database.

Two HTTP clients are available: ``client`` is anonymous (a public visitor), and
``auth_client`` is logged in as a test user (sends ``Authorization: Bearer <token>``).
"""

from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app import models  # noqa: F401  (registers the models on Base.metadata)
from app.config import settings
from app.db import Base, get_db
from app.main import app

# Safety net: the suite deletes data, so refuse to run against the real database.
assert settings.test_database_url != settings.database_url, (
    "TEST_DATABASE_URL must point to a separate database"
)

test_engine = create_async_engine(settings.test_database_url)
TestSessionLocal = async_sessionmaker(test_engine, expire_on_commit=False)


async def override_get_db() -> AsyncIterator[AsyncSession]:
    """Replacement for ``app.db.get_db`` that yields sessions on the test database."""
    async with TestSessionLocal() as session:
        yield session


@pytest.fixture(scope="session", autouse=True)
async def test_schema() -> AsyncIterator[None]:
    """Build a fresh schema in the test database once for the whole test run."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield
    await test_engine.dispose()


@pytest.fixture(autouse=True)
async def clean_tables() -> AsyncIterator[None]:
    """Empty every table after each test so tests cannot affect one another."""
    yield
    table_names = ", ".join(table.name for table in Base.metadata.sorted_tables)
    if table_names:  # no tables exist until models are added in Phase 2
        async with test_engine.begin() as conn:
            await conn.execute(text(f"TRUNCATE {table_names} RESTART IDENTITY CASCADE"))


TEST_USER = {"email": "tester@acme.com", "full_name": "Test User", "password": "s3cret-pass"}


@pytest.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """Anonymous HTTP client that calls the FastAPI app in-process (test database)."""
    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as async_client:
        yield async_client
    app.dependency_overrides.clear()


async def login(client: AsyncClient, email: str, password: str) -> str:
    """Log in through the API (OAuth2 form data) and return the access token."""
    response = await client.post("/auth/login", data={"username": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture
async def auth_client(client: AsyncClient) -> AsyncIterator[AsyncClient]:
    """A second client, logged in as TEST_USER, for endpoints that require a token."""
    response = await client.post("/auth/register", json=TEST_USER)
    assert response.status_code == 201, response.text
    token = await login(client, TEST_USER["email"], TEST_USER["password"])
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        headers={"Authorization": f"Bearer {token}"},
    ) as logged_in:
        yield logged_in


def event_payload(**overrides: Any) -> dict[str, Any]:
    """Build a valid event request body; pass keyword arguments to change fields.

    The date is always 30 days from now, so the payload never goes stale.
    """
    payload: dict[str, Any] = {
        "title": "Python Async Workshop",
        "description": "Hands-on asyncio and FastAPI.",
        "event_date": (datetime.now(UTC) + timedelta(days=30)).isoformat(),
        "location": "Conference Room B",
        "max_capacity": 30,
    }
    payload.update(overrides)
    return payload


@pytest.fixture
def make_event(auth_client: AsyncClient) -> Callable[..., Awaitable[dict[str, Any]]]:
    """Factory fixture: ``await make_event(title="X")`` creates an event, returns its JSON."""

    async def _make_event(**overrides: Any) -> dict[str, Any]:
        response = await auth_client.post("/events", json=event_payload(**overrides))
        assert response.status_code == 201, response.text
        return response.json()

    return _make_event

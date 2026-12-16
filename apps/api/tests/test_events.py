"""Tests for the /events CRUD endpoints: success paths, validation (422) and 404s.

Requests use ``auth_client`` (logged in); auth rules themselves are in test_auth.py.
"""

from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient

from app.models import Event
from tests.conftest import TestSessionLocal, event_payload

MISSING_ID = 999_999

# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------


async def test_create_event_returns_201_and_the_event(auth_client: AsyncClient) -> None:
    payload = event_payload(title="Q4 Product Launch", max_capacity=120)

    response = await auth_client.post("/events", json=payload)

    assert response.status_code == 201
    body = response.json()
    assert body["id"] > 0
    assert body["title"] == "Q4 Product Launch"
    assert body["max_capacity"] == 120
    assert "created_at" in body and "updated_at" in body


async def test_create_event_is_persisted_in_database(auth_client: AsyncClient) -> None:
    response = await auth_client.post("/events", json=event_payload(title="Persist me"))

    async with TestSessionLocal() as session:
        saved = await session.get(Event, response.json()["id"])
    assert saved is not None
    assert saved.title == "Persist me"


async def test_create_event_strips_whitespace_from_title(auth_client: AsyncClient) -> None:
    response = await auth_client.post("/events", json=event_payload(title="  Team Lunch  "))

    assert response.status_code == 201
    assert response.json()["title"] == "Team Lunch"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("title", ""),
        ("title", "   "),
        ("title", "x" * 201),
        ("location", ""),
        ("max_capacity", 0),
        ("max_capacity", -5),
        ("max_capacity", "many"),
        ("event_date", "not-a-date"),
        ("event_date", "2027-03-20T10:00:00"),  # no timezone
        ("event_date", (datetime.now(UTC) - timedelta(days=1)).isoformat()),  # past
    ],
)
async def test_create_event_rejects_invalid_data(
    auth_client: AsyncClient, field: str, value: object
) -> None:
    response = await auth_client.post("/events", json=event_payload(**{field: value}))

    assert response.status_code == 422
    # The error points at the offending field.
    assert any(error["loc"][-1] == field for error in response.json()["detail"])


@pytest.mark.parametrize("missing_field", ["title", "event_date", "location", "max_capacity"])
async def test_create_event_requires_fields(auth_client: AsyncClient, missing_field: str) -> None:
    payload = event_payload()
    del payload[missing_field]

    response = await auth_client.post("/events", json=payload)

    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------


async def test_list_events_returns_all_sorted_by_date(auth_client: AsyncClient, make_event) -> None:
    later = (datetime.now(UTC) + timedelta(days=60)).isoformat()
    sooner = (datetime.now(UTC) + timedelta(days=5)).isoformat()
    await make_event(title="Later", event_date=later)
    await make_event(title="Sooner", event_date=sooner)

    response = await auth_client.get("/events")

    assert response.status_code == 200
    assert [event["title"] for event in response.json()["items"]] == ["Sooner", "Later"]


async def test_list_events_empty(auth_client: AsyncClient) -> None:
    response = await auth_client.get("/events")

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "skip": 0, "limit": 10}


async def test_get_event_by_id(auth_client: AsyncClient, make_event) -> None:
    created = await make_event(title="Hackathon")

    response = await auth_client.get(f"/events/{created['id']}")

    assert response.status_code == 200
    assert response.json() == created


async def test_get_missing_event_returns_404(auth_client: AsyncClient) -> None:
    response = await auth_client.get(f"/events/{MISSING_ID}")

    assert response.status_code == 404
    assert response.json() == {"detail": f"Event {MISSING_ID} not found"}


async def test_event_id_must_be_positive(auth_client: AsyncClient) -> None:
    response = await auth_client.get("/events/0")

    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Update
# ---------------------------------------------------------------------------


async def test_update_event_replaces_fields(auth_client: AsyncClient, make_event) -> None:
    created = await make_event()
    new_data = event_payload(title="Renamed", location="Auditorium", max_capacity=50)

    response = await auth_client.put(f"/events/{created['id']}", json=new_data)

    assert response.status_code == 200
    body = response.json()
    assert (body["title"], body["location"], body["max_capacity"]) == ("Renamed", "Auditorium", 50)
    # The change is really stored, not just echoed back.
    assert (await auth_client.get(f"/events/{created['id']}")).json()["title"] == "Renamed"


async def test_update_event_requires_all_fields(auth_client: AsyncClient, make_event) -> None:
    created = await make_event()

    response = await auth_client.put(f"/events/{created['id']}", json={"title": "Only a title"})

    assert response.status_code == 422


async def test_update_event_rejects_invalid_capacity(auth_client: AsyncClient, make_event) -> None:
    created = await make_event()

    response = await auth_client.put(f"/events/{created['id']}", json=event_payload(max_capacity=0))

    assert response.status_code == 422


async def test_update_missing_event_returns_404(auth_client: AsyncClient) -> None:
    response = await auth_client.put(f"/events/{MISSING_ID}", json=event_payload())

    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------


async def test_delete_event_returns_204_and_removes_it(
    auth_client: AsyncClient, make_event
) -> None:
    created = await make_event()

    response = await auth_client.delete(f"/events/{created['id']}")

    assert response.status_code == 204
    assert response.content == b""
    assert (await auth_client.get(f"/events/{created['id']}")).status_code == 404


async def test_delete_missing_event_returns_404(auth_client: AsyncClient) -> None:
    response = await auth_client.delete(f"/events/{MISSING_ID}")

    assert response.status_code == 404

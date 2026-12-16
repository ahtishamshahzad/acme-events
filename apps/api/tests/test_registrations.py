"""Tests for registrations and the three business rules.

Rules: no duplicate registration (409), no registration beyond capacity (409),
no registration for a non-existent event (404).
"""

import asyncio

import pytest
from httpx import AsyncClient

from tests.conftest import event_payload

MISSING_ID = 999_999


def person(name: str = "Ayesha Khan", email: str = "ayesha@acme.com") -> dict[str, str]:
    """Build a registration request body."""
    return {"employee_name": name, "employee_email": email}


async def register(client: AsyncClient, event_id: int, **kwargs: str):
    """POST a registration and return the raw response."""
    return await client.post(f"/events/{event_id}/registrations", json=person(**kwargs))


# ---------------------------------------------------------------------------
# Register
# ---------------------------------------------------------------------------


async def test_register_returns_201_and_updates_seats(client: AsyncClient, make_event) -> None:
    event = await make_event(max_capacity=3)
    assert (event["registered_count"], event["seats_left"]) == (0, 3)

    response = await register(client, event["id"])

    assert response.status_code == 201
    body = response.json()
    assert body["event_id"] == event["id"]
    assert body["employee_email"] == "ayesha@acme.com"
    refreshed = (await client.get(f"/events/{event['id']}")).json()
    assert (refreshed["registered_count"], refreshed["seats_left"]) == (1, 2)


async def test_register_normalises_email_to_lower_case(client: AsyncClient, make_event) -> None:
    event = await make_event()

    response = await register(client, event["id"], email="Ayesha.Khan@ACME.com")

    assert response.json()["employee_email"] == "ayesha.khan@acme.com"


async def test_duplicate_registration_returns_409(client: AsyncClient, make_event) -> None:
    event = await make_event()
    await register(client, event["id"], email="ali@acme.com")

    # Same person, different capitalisation -> still a duplicate.
    response = await register(client, event["id"], email="ALI@acme.com")

    assert response.status_code == 409
    assert "already registered" in response.json()["detail"]


async def test_same_employee_can_register_for_different_events(
    client: AsyncClient, make_event
) -> None:
    first, second = await make_event(title="First"), await make_event(title="Second")

    assert (await register(client, first["id"])).status_code == 201
    assert (await register(client, second["id"])).status_code == 201


async def test_full_event_returns_409(client: AsyncClient, make_event) -> None:
    event = await make_event(max_capacity=2)
    await register(client, event["id"], email="a@acme.com")
    await register(client, event["id"], email="b@acme.com")

    response = await register(client, event["id"], email="c@acme.com")

    assert response.status_code == 409
    assert response.json() == {"detail": f"Event {event['id']} is full"}


async def test_register_for_missing_event_returns_404(client: AsyncClient) -> None:
    response = await register(client, MISSING_ID)

    assert response.status_code == 404
    assert response.json() == {"detail": f"Event {MISSING_ID} not found"}


@pytest.mark.parametrize(
    "body",
    [
        {"employee_name": "", "employee_email": "a@acme.com"},
        {"employee_name": "   ", "employee_email": "a@acme.com"},
        {"employee_name": "Ali", "employee_email": "not-an-email"},
        {"employee_name": "Ali"},
        {"employee_email": "a@acme.com"},
        {},
    ],
)
async def test_invalid_registration_data_returns_422(
    client: AsyncClient, make_event, body: dict
) -> None:
    event = await make_event()

    response = await client.post(f"/events/{event['id']}/registrations", json=body)

    assert response.status_code == 422


async def test_simultaneous_registrations_never_exceed_capacity(
    client: AsyncClient, make_event
) -> None:
    """Five people grab two seats at the same moment: exactly two must succeed."""
    event = await make_event(max_capacity=2)

    responses = await asyncio.gather(
        *(register(client, event["id"], email=f"user{i}@acme.com") for i in range(5))
    )

    codes = sorted(response.status_code for response in responses)
    assert codes == [201, 201, 409, 409, 409]
    assert (await client.get(f"/events/{event['id']}")).json()["seats_left"] == 0


async def test_simultaneous_duplicate_registrations_create_only_one(
    client: AsyncClient, make_event
) -> None:
    event = await make_event(max_capacity=10)

    responses = await asyncio.gather(*(register(client, event["id"]) for _ in range(3)))

    assert sorted(response.status_code for response in responses) == [201, 409, 409]


# ---------------------------------------------------------------------------
# List
# ---------------------------------------------------------------------------


async def test_list_registrations_in_registration_order(client: AsyncClient, make_event) -> None:
    event = await make_event()
    await register(client, event["id"], name="First", email="first@acme.com")
    await register(client, event["id"], name="Second", email="second@acme.com")

    response = await client.get(f"/events/{event['id']}/registrations")

    assert response.status_code == 200
    assert [r["employee_name"] for r in response.json()["items"]] == ["First", "Second"]


async def test_list_registrations_only_returns_that_events(client: AsyncClient, make_event) -> None:
    mine, other = await make_event(), await make_event()
    await register(client, mine["id"], email="me@acme.com")
    await register(client, other["id"], email="you@acme.com")

    response = await client.get(f"/events/{mine['id']}/registrations")

    assert [r["employee_email"] for r in response.json()["items"]] == ["me@acme.com"]


async def test_list_registrations_for_missing_event_returns_404(client: AsyncClient) -> None:
    response = await client.get(f"/events/{MISSING_ID}/registrations")

    assert response.status_code == 404


# ---------------------------------------------------------------------------
# Cancel
# ---------------------------------------------------------------------------


async def test_cancel_registration_frees_the_seat(client: AsyncClient, make_event) -> None:
    event = await make_event(max_capacity=1)
    registration = (await register(client, event["id"], email="a@acme.com")).json()
    assert (await register(client, event["id"], email="b@acme.com")).status_code == 409

    response = await client.delete(f"/registrations/{registration['id']}")

    assert response.status_code == 204
    assert response.content == b""
    assert (await register(client, event["id"], email="b@acme.com")).status_code == 201


async def test_cancel_twice_returns_404(client: AsyncClient, make_event) -> None:
    event = await make_event()
    registration = (await register(client, event["id"])).json()
    await client.delete(f"/registrations/{registration['id']}")

    response = await client.delete(f"/registrations/{registration['id']}")

    assert response.status_code == 404
    assert response.json() == {"detail": f"Registration {registration['id']} not found"}


# ---------------------------------------------------------------------------
# Interaction with events
# ---------------------------------------------------------------------------


async def test_deleting_event_removes_its_registrations(
    client: AsyncClient, auth_client: AsyncClient, make_event
) -> None:
    event = await make_event()
    registration = (await register(client, event["id"])).json()

    await auth_client.delete(f"/events/{event['id']}")

    assert (await client.get(f"/events/{event['id']}/registrations")).status_code == 404
    assert (await client.delete(f"/registrations/{registration['id']}")).status_code == 404


async def test_capacity_cannot_drop_below_registrations(
    client: AsyncClient, auth_client: AsyncClient, make_event
) -> None:
    event = await make_event(max_capacity=3)
    await register(client, event["id"], email="a@acme.com")
    await register(client, event["id"], email="b@acme.com")

    url = f"/events/{event['id']}"
    too_low = await auth_client.put(url, json=event_payload(max_capacity=1))
    exact = await auth_client.put(url, json=event_payload(max_capacity=2))

    assert too_low.status_code == 409
    assert exact.status_code == 200
    assert exact.json()["seats_left"] == 0

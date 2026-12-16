"""Tests for pagination (skip/limit) and event search/filtering (title, date)."""

from datetime import UTC, date, datetime, time, timedelta

import pytest
from httpx import AsyncClient

# A day safely in the future; the date filter works on UTC calendar days.
DAY: date = (datetime.now(UTC) + timedelta(days=60)).date()


def at(day: date, hour: int, minute: int = 0) -> str:
    """ISO timestamp (UTC) for a given day and time, for event_date."""
    return datetime.combine(day, time(hour, minute), tzinfo=UTC).isoformat()


# ---------------------------------------------------------------------------
# Pagination
# ---------------------------------------------------------------------------


async def test_pagination_returns_requested_slice_and_total(
    client: AsyncClient, make_event
) -> None:
    for i in range(15):
        await make_event(title=f"Event {i:02d}", event_date=at(DAY, 8, i))

    first = (await client.get("/events")).json()
    last = (await client.get("/events", params={"skip": 10, "limit": 10})).json()

    assert (len(first["items"]), first["total"], first["skip"], first["limit"]) == (10, 15, 0, 10)
    assert (len(last["items"]), last["total"], last["skip"]) == (5, 15, 10)
    # Pages are consecutive and never overlap.
    titles = [e["title"] for e in first["items"] + last["items"]]
    assert titles == [f"Event {i:02d}" for i in range(15)]


async def test_skip_beyond_the_end_returns_empty_page(client: AsyncClient, make_event) -> None:
    await make_event()

    body = (await client.get("/events", params={"skip": 50})).json()

    assert body["items"] == []
    assert body["total"] == 1


@pytest.mark.parametrize(
    "params",
    [{"limit": 0}, {"limit": 101}, {"skip": -1}, {"limit": "ten"}],
)
async def test_out_of_range_pagination_returns_422(client: AsyncClient, params: dict) -> None:
    response = await client.get("/events", params=params)

    assert response.status_code == 422


async def test_maximum_limit_is_accepted(client: AsyncClient) -> None:
    response = await client.get("/events", params={"limit": 100})

    assert response.status_code == 200


# ---------------------------------------------------------------------------
# Title search
# ---------------------------------------------------------------------------


async def test_title_search_is_partial_and_case_insensitive(
    client: AsyncClient, make_event
) -> None:
    await make_event(title="Python Workshop")
    await make_event(title="Advanced PYTHON Typing")
    await make_event(title="Team Lunch")

    body = (await client.get("/events", params={"title": "python"})).json()

    assert sorted(e["title"] for e in body["items"]) == [
        "Advanced PYTHON Typing",
        "Python Workshop",
    ]
    assert body["total"] == 2


@pytest.mark.parametrize(("search", "expected"), [("100%", "100% Uptime Party"), ("a_b", "a_b")])
async def test_title_search_treats_wildcards_literally(
    client: AsyncClient, make_event, search: str, expected: str
) -> None:
    await make_event(title="100% Uptime Party")
    await make_event(title="1000 Days Without Bugs")
    await make_event(title="a_b")
    await make_event(title="axb")

    body = (await client.get("/events", params={"title": search})).json()

    assert [e["title"] for e in body["items"]] == [expected]


async def test_empty_title_filter_returns_422(client: AsyncClient) -> None:
    response = await client.get("/events", params={"title": ""})

    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Date filter
# ---------------------------------------------------------------------------


async def test_date_filter_includes_whole_day_only(client: AsyncClient, make_event) -> None:
    await make_event(title="day before", event_date=at(DAY - timedelta(days=1), 23, 59))
    await make_event(title="midnight", event_date=at(DAY, 0, 0))
    await make_event(title="late", event_date=at(DAY, 23, 59))
    await make_event(title="day after", event_date=at(DAY + timedelta(days=1), 0, 0))

    body = (await client.get("/events", params={"date": DAY.isoformat()})).json()

    assert [e["title"] for e in body["items"]] == ["midnight", "late"]


@pytest.mark.parametrize("bad_date", ["2027-13-45", "tomorrow", "20-03-2027"])
async def test_invalid_date_filter_returns_422(client: AsyncClient, bad_date: str) -> None:
    response = await client.get("/events", params={"date": bad_date})

    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Combined
# ---------------------------------------------------------------------------


async def test_title_date_and_pagination_combine(client: AsyncClient, make_event) -> None:
    for i in range(3):
        await make_event(title=f"Python talk {i}", event_date=at(DAY, 9 + i))
    await make_event(title="Team Lunch", event_date=at(DAY, 13))  # wrong title
    await make_event(title="Python talk late", event_date=at(DAY + timedelta(days=1), 9))

    params = {"title": "py", "date": DAY.isoformat(), "skip": 1, "limit": 1}
    body = (await client.get("/events", params=params)).json()

    assert body["total"] == 3  # counts every match, not just this page
    assert [e["title"] for e in body["items"]] == ["Python talk 1"]


# ---------------------------------------------------------------------------
# Registrations list pagination
# ---------------------------------------------------------------------------


async def test_registrations_list_is_paginated(client: AsyncClient, make_event) -> None:
    event = await make_event()
    for i in range(3):
        await client.post(
            f"/events/{event['id']}/registrations",
            json={"employee_name": f"P{i}", "employee_email": f"p{i}@acme.com"},
        )
    url = f"/events/{event['id']}/registrations"

    page1 = (await client.get(url, params={"limit": 2})).json()
    page2 = (await client.get(url, params={"skip": 2, "limit": 2})).json()

    assert [r["employee_name"] for r in page1["items"]] == ["P0", "P1"]
    assert [r["employee_name"] for r in page2["items"]] == ["P2"]
    assert page1["total"] == page2["total"] == 3
    assert (await client.get(url, params={"limit": 0})).status_code == 422

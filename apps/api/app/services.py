"""Business logic and database operations.

Endpoints in ``main.py`` stay thin: they call one function here and return its result.
Rules such as "no duplicate registrations" live in this module, and problems are
reported by raising domain exceptions (not HTTP errors), which ``main.py`` maps to
status codes. That keeps this layer independent of the web framework and easy to test.
"""

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Event
from app.schemas import EventCreate, EventUpdate

# ---------------------------------------------------------------------------
# Domain exceptions
# ---------------------------------------------------------------------------


class NotFoundError(Exception):
    """Base class for "resource does not exist" errors (mapped to HTTP 404)."""


class EventNotFoundError(NotFoundError):
    """Raised when no event has the requested id."""

    def __init__(self, event_id: int) -> None:
        """Build the error message from the missing event's id."""
        super().__init__(f"Event {event_id} not found")


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------


async def create_event(db: AsyncSession, data: EventCreate) -> Event:
    """Insert a new event and return it with its generated id and timestamps."""
    event = Event(**data.model_dump())
    db.add(event)
    await db.commit()
    # Reload columns the database filled in itself (id, created_at, updated_at).
    await db.refresh(event)
    return event


async def list_events(db: AsyncSession) -> Sequence[Event]:
    """Return all events, soonest first (ties broken by id for a stable order)."""
    result = await db.execute(select(Event).order_by(Event.event_date, Event.id))
    return result.scalars().all()


async def get_event(db: AsyncSession, event_id: int) -> Event:
    """Return one event by id.

    Raises:
        EventNotFoundError: if no event has this id.
    """
    event = await db.get(Event, event_id)
    if event is None:
        raise EventNotFoundError(event_id)
    return event


async def update_event(db: AsyncSession, event_id: int, data: EventUpdate) -> Event:
    """Replace every editable field of an event (PUT semantics).

    Raises:
        EventNotFoundError: if no event has this id.
    """
    event = await get_event(db, event_id)
    for field, value in data.model_dump().items():
        setattr(event, field, value)
    await db.commit()
    await db.refresh(event)  # pick up the new updated_at set by the database
    return event


async def delete_event(db: AsyncSession, event_id: int) -> None:
    """Delete an event.

    Raises:
        EventNotFoundError: if no event has this id.
    """
    event = await get_event(db, event_id)
    await db.delete(event)
    await db.commit()

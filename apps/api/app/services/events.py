"""Event operations: create, list (with filters and pagination), get, update, delete."""

from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Event, Registration
from app.schemas import EventCreate, EventUpdate
from app.services.exceptions import CapacityBelowRegistrationsError, EventNotFoundError
from app.services.pagination import PageResult


async def create_event(db: AsyncSession, data: EventCreate) -> Event:
    """Insert a new event and return it with its generated id and timestamps."""
    event = Event(**data.model_dump())
    db.add(event)
    await db.commit()
    # Reload columns the database filled in itself (id, created_at, updated_at).
    await db.refresh(event)
    return event


def _escape_like(text: str) -> str:
    """Escape LIKE wildcards so user input is matched literally ("100%" means "100%")."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


async def list_events(
    db: AsyncSession,
    *,
    skip: int,
    limit: int,
    title: str | None = None,
    on_date: date | None = None,
) -> PageResult[Event]:
    """Return one page of events, soonest first, optionally filtered.

    Args:
        db: Database session.
        skip: Number of matching events to skip.
        limit: Maximum number of events to return.
        title: Keep events whose title contains this text (case-insensitive).
        on_date: Keep events taking place on this calendar day (UTC).
    """
    # Collect the WHERE conditions once and reuse them for both queries below, so the
    # total always counts exactly the records the filters match.
    conditions: list[ColumnElement[bool]] = []
    if title:
        conditions.append(Event.title.ilike(f"%{_escape_like(title)}%", escape="\\"))
    if on_date:
        # A range on the raw column (not DATE(event_date) = ...) so the index is used.
        day_start = datetime.combine(on_date, time.min, tzinfo=UTC)
        conditions.append(Event.event_date >= day_start)
        conditions.append(Event.event_date < day_start + timedelta(days=1))

    total = await db.scalar(select(func.count(Event.id)).where(*conditions))
    # Always ORDER BY before OFFSET/LIMIT, otherwise pages could overlap or skip rows.
    result = await db.execute(
        select(Event)
        .where(*conditions)
        .order_by(Event.event_date, Event.id)
        .offset(skip)
        .limit(limit)
    )
    return PageResult(items=result.scalars().all(), total=total or 0, skip=skip, limit=limit)


async def get_event(db: AsyncSession, event_id: int) -> Event:
    """Return one event by id.

    Raises:
        EventNotFoundError: if no event has this id.
    """
    event = await db.get(Event, event_id)
    if event is None:
        raise EventNotFoundError(event_id)
    return event


async def lock_event(db: AsyncSession, event_id: int) -> Event:
    """Load an event and lock its row until the current transaction ends.

    ``SELECT ... FOR UPDATE`` makes any other transaction that wants to lock the same
    event (another registration, a capacity change) wait until we commit or roll back.
    This is what stops two simultaneous requests from both taking the last seat.

    Raises:
        EventNotFoundError: if no event has this id.
    """
    result = await db.execute(select(Event).where(Event.id == event_id).with_for_update(of=Event))
    event = result.scalar_one_or_none()
    if event is None:
        raise EventNotFoundError(event_id)
    return event


async def count_registrations(db: AsyncSession, event_id: int) -> int:
    """Count an event's registrations with a fresh query.

    Must run *after* ``lock_event``: in PostgreSQL's default isolation level each new
    statement sees everything committed before it started, so a request that had to
    wait for the lock now sees the registration made by the request that held it.
    (``event.registered_count`` was read by the locking query itself, possibly before
    that wait, so it is not used for the capacity decision.)
    """
    result = await db.execute(
        select(func.count(Registration.id)).where(Registration.event_id == event_id)
    )
    return result.scalar_one()


async def update_event(db: AsyncSession, event_id: int, data: EventUpdate) -> Event:
    """Replace every editable field of an event (PUT semantics).

    Raises:
        EventNotFoundError: if no event has this id.
        CapacityBelowRegistrationsError: if the new capacity is below current registrations.
    """
    event = await lock_event(db, event_id)
    registered = await count_registrations(db, event_id)
    if data.max_capacity < registered:
        raise CapacityBelowRegistrationsError(registered)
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

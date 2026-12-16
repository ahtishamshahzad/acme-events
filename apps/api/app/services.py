"""Business logic and database operations.

Endpoints in ``main.py`` stay thin: they call one function here and return its result.
Rules such as "no duplicate registrations" live in this module, and problems are
reported by raising domain exceptions (not HTTP errors), which ``main.py`` maps to
status codes. That keeps this layer independent of the web framework and easy to test.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app import security
from app.models import Event, Registration, User
from app.schemas import EventCreate, EventUpdate, RegistrationCreate, UserCreate


@dataclass(frozen=True)
class PageResult[T]:
    """One page of results returned by a list function."""

    items: Sequence[T]
    total: int  # matching records across all pages
    skip: int
    limit: int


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


class RegistrationNotFoundError(NotFoundError):
    """Raised when no registration has the requested id."""

    def __init__(self, registration_id: int) -> None:
        """Build the error message from the missing registration's id."""
        super().__init__(f"Registration {registration_id} not found")


class ConflictError(Exception):
    """Base class for requests that clash with the current state (mapped to HTTP 409)."""


class DuplicateRegistrationError(ConflictError):
    """Raised when an employee is already registered for the event."""

    def __init__(self, email: str, event_id: int) -> None:
        """Build the error message from the email and event id."""
        super().__init__(f"{email} is already registered for event {event_id}")


class EventFullError(ConflictError):
    """Raised when an event has no seats left."""

    def __init__(self, event_id: int) -> None:
        """Build the error message from the full event's id."""
        super().__init__(f"Event {event_id} is full")


class EmailAlreadyRegisteredError(ConflictError):
    """Raised when signing up with an email that already has an account."""

    def __init__(self, email: str) -> None:
        """Build the error message from the email."""
        super().__init__(f"An account with email {email} already exists")


class AuthenticationError(Exception):
    """Base class for "who are you?" failures (mapped to HTTP 401)."""


class InvalidCredentialsError(AuthenticationError):
    """Raised on a failed login. Same message for unknown email and wrong password."""

    def __init__(self) -> None:
        """Use one generic message so attackers cannot tell which part was wrong."""
        super().__init__("Incorrect email or password")


class CapacityBelowRegistrationsError(ConflictError):
    """Raised when an update would set capacity below the current number of registrations."""

    def __init__(self, registered: int) -> None:
        """Build the error message from the current number of registrations."""
        super().__init__(
            f"max_capacity cannot be lower than the {registered} existing registrations"
        )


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


async def _lock_event(db: AsyncSession, event_id: int) -> Event:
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


async def _count_registrations(db: AsyncSession, event_id: int) -> int:
    """Count an event's registrations with a fresh query.

    Must run *after* ``_lock_event``: in PostgreSQL's default isolation level each new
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
    event = await _lock_event(db, event_id)
    registered = await _count_registrations(db, event_id)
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


# ---------------------------------------------------------------------------
# Registrations
# ---------------------------------------------------------------------------


async def register_for_event(
    db: AsyncSession, event_id: int, data: RegistrationCreate
) -> Registration:
    """Register an employee for an event, enforcing the three business rules.

    Raises:
        EventNotFoundError: the event does not exist (404).
        DuplicateRegistrationError: this email is already registered for the event (409).
        EventFullError: the event has reached its maximum capacity (409).
    """
    # Rule 1 — the event must exist. Lock it so concurrent registrations queue up here.
    event = await _lock_event(db, event_id)

    # Rule 2 — no duplicate registration (email already lower-cased by the schema).
    duplicate = await db.scalar(
        select(Registration.id).where(
            Registration.event_id == event_id,
            Registration.employee_email == data.employee_email,
        )
    )
    if duplicate is not None:
        raise DuplicateRegistrationError(data.employee_email, event_id)

    # Rule 3 — capacity. Counted after taking the lock (see _count_registrations).
    if await _count_registrations(db, event_id) >= event.max_capacity:
        raise EventFullError(event_id)

    registration = Registration(event_id=event_id, **data.model_dump())
    db.add(registration)
    try:
        await db.commit()  # also releases the row lock
    except IntegrityError as exc:
        # Safety net: the UNIQUE(event_id, employee_email) constraint caught a duplicate
        # that slipped past the check above. Undo and report it like any duplicate.
        await db.rollback()
        raise DuplicateRegistrationError(data.employee_email, event_id) from exc
    await db.refresh(registration)
    return registration


async def list_registrations(
    db: AsyncSession, event_id: int, *, skip: int, limit: int
) -> PageResult[Registration]:
    """Return one page of an event's registrations, oldest first.

    Raises:
        EventNotFoundError: if no event has this id.
    """
    await get_event(db, event_id)  # 404 for an unknown event, rather than an empty list
    condition = Registration.event_id == event_id
    total = await db.scalar(select(func.count(Registration.id)).where(condition))
    result = await db.execute(
        select(Registration)
        .where(condition)
        .order_by(Registration.registered_at, Registration.id)
        .offset(skip)
        .limit(limit)
    )
    return PageResult(items=result.scalars().all(), total=total or 0, skip=skip, limit=limit)


async def cancel_registration(db: AsyncSession, registration_id: int) -> None:
    """Delete a registration, freeing its seat.

    Raises:
        RegistrationNotFoundError: if no registration has this id.
    """
    registration = await db.get(Registration, registration_id)
    if registration is None:
        raise RegistrationNotFoundError(registration_id)
    await db.delete(registration)
    await db.commit()


# ---------------------------------------------------------------------------
# Users & authentication
# ---------------------------------------------------------------------------


async def register_user(db: AsyncSession, data: UserCreate) -> User:
    """Create a user account, storing only a hash of the password.

    Raises:
        EmailAlreadyRegisteredError: if the email already has an account (409).
    """
    if await db.scalar(select(User.id).where(User.email == data.email)) is not None:
        raise EmailAlreadyRegisteredError(data.email)
    user = User(
        email=data.email,
        full_name=data.full_name,
        hashed_password=security.hash_password(data.password),
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as exc:  # two sign-ups with the same email at the same moment
        await db.rollback()
        raise EmailAlreadyRegisteredError(data.email) from exc
    await db.refresh(user)
    return user


async def authenticate_user(db: AsyncSession, email: str, password: str) -> User:
    """Return the user if the email and password match.

    Raises:
        InvalidCredentialsError: unknown email or wrong password (401).
    """
    user = await db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None:
        # Spend the same time as a real check so timing does not reveal valid emails.
        security.verify_password(password, security.DUMMY_PASSWORD_HASH)
        raise InvalidCredentialsError()
    if not security.verify_password(password, user.hashed_password):
        raise InvalidCredentialsError()
    return user


def issue_access_token(user: User) -> str:
    """Create a signed access token identifying this user."""
    return security.create_access_token(subject=str(user.id))


async def get_user_from_token(db: AsyncSession, token: str) -> User:
    """Resolve a bearer token to its user.

    Raises:
        AuthenticationError: invalid/expired token, or its user no longer exists (401).
    """
    try:
        user_id = int(security.decode_access_token(token))
    except (security.InvalidTokenError, ValueError) as exc:
        raise AuthenticationError("Could not validate credentials") from exc
    user = await db.get(User, user_id)
    if user is None:
        raise AuthenticationError("Could not validate credentials")
    return user

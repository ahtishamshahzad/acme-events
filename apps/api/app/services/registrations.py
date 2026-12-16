"""Registration operations, including the three business rules for registering."""

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Registration
from app.schemas import RegistrationCreate
from app.services.events import count_registrations, get_event, lock_event
from app.services.exceptions import (
    DuplicateRegistrationError,
    EventFullError,
    RegistrationNotFoundError,
)
from app.services.pagination import PageResult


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
    event = await lock_event(db, event_id)

    # Rule 2 — no duplicate registration (email already lower-cased by the schema).
    duplicate = await db.scalar(
        select(Registration.id).where(
            Registration.event_id == event_id,
            Registration.employee_email == data.employee_email,
        )
    )
    if duplicate is not None:
        raise DuplicateRegistrationError(data.employee_email, event_id)

    # Rule 3 — capacity. Counted after taking the lock (see count_registrations).
    if await count_registrations(db, event_id) >= event.max_capacity:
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

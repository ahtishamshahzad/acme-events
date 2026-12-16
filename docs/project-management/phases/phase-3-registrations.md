# Phase 3 — Registrations + Business Rules

**Goal:** register, list and cancel work. All 3 rules are enforced **in `services.py`** with the correct codes: duplicate → 409, full → 409, unknown event → 404.
**Branch:** `feature/registrations` · **Rubric:** M3 (8), M4 (7), M5, M6
**Learn first:** L3.

## Step 3.1 — `models.py`: `Registration` + relationship

- Fields: see [02-architecture.md](../02-architecture.md#data-model).
- `event_id: Mapped[int] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)`
- `__table_args__ = (UniqueConstraint("event_id", "employee_email", name="uq_registration_event_email"),)`
- On `Event`: `registrations: Mapped[list["Registration"]] = relationship(back_populates="event", cascade="all, delete-orphan")`

> **Async trap:** never touch `event.registrations` (a lazy load) outside a query in async code. You will get
> `MissingGreenlet`. Count with a query instead (Step 3.3), or load eagerly with `selectinload`.

Drop and recreate the tables (see the Phase 2 note) after adding the model.

## Step 3.2 — Schemas
`RegistrationCreate` (lower-case the email in a validator, so `ALI@acme.com` counts as a duplicate of `ali@acme.com`), `RegistrationRead`.
Now finish `EventRead.registered_count` and `seats_left`. You decide how. Options:
(a) the service attaches the computed counts to the object before returning it, or (b) a column_property / subquery.
(a) is simpler. Ask Claude to explain (b) if you're curious.

## Step 3.3 — Service: `register_for_event(db, event_id, data)`

The order matters. Write it in this order and **comment each step**:
1. Load the event **with a row lock**:
   `select(Event).where(Event.id == event_id).with_for_update()` → none → `EventNotFoundError` (**404**)
2. Duplicate check: does a registration with `(event_id, email)` exist? → `DuplicateRegistrationError` (**409**)
3. Capacity check: `select(func.count()).select_from(Registration).where(Registration.event_id == event_id)` ≥ `max_capacity` → `EventFullError` (**409**)
4. Insert, then `commit`. Wrap the commit in `try/except IntegrityError` → `rollback` → raise `DuplicateRegistrationError`. That is the safety net for races.

Why the lock? Without it, two requests can both count "1 of 2 seats taken" and both insert, so 3 people sit in 2 seats.
The lock makes the second request wait until the first commits. **Be ready to explain this in the video.** It is a strong "implementation decision" talking point.

Also write:
- `list_registrations(db, event_id)`: first `get_event` (404 if missing), then select ordered by `registered_at`
- `cancel_registration(db, registration_id)`: `RegistrationNotFoundError` (404), delete, commit
- `update_event`: now refuse `max_capacity` below the current count → `CapacityBelowRegistrationsError` (409)

## Step 3.4 — Routes + handlers

Several domain errors map to the same status. Avoid one handler per class (DRY). Options: a base class
`class ConflictError(Exception)` that the 409 errors inherit from, and the same for `NotFoundError` → one handler each.
Routes: `POST /events/{event_id}/registrations` (201), `GET /events/{event_id}/registrations`, `DELETE /registrations/{registration_id}` (204), all with `tags=["Registrations"]`.

✅ **Checkpoint (Swagger):** event with capacity 2 → register A (201) → A again (409) → B (201) → C (409 full) → cancel A (204) → C (201) → register for event 999999 (404).

## Step 3.5 — Tests (`tests/test_registrations.py`)
Every *Registrations* scenario in [03-api-spec.md](../03-api-spec.md). Include the case-insensitive duplicate and "same person, different events".
Stretch (impressive in the demo): a concurrency test that fires 5 registrations with `asyncio.gather` at a capacity-2 event and asserts exactly 2 got 201.

## Step 3.6 — Commits / PR
`feat(registrations): add Registration model with unique constraint` → `feat(registrations): add schemas` →
`feat(registrations): enforce duplicate, capacity and existence rules` → `feat(registrations): add endpoints` →
`feat(events): expose registered_count and seats_left` → `test(registrations): cover business rules`

## Self-check questions
1. Name the three business rules, the HTTP code for each, and the line in `services.py` that enforces it.
2. Why do you need both the service check **and** the DB unique constraint?
3. What does `with_for_update()` do in PostgreSQL?

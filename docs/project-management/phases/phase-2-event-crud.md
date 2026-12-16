# Phase 2 — Event CRUD + Validation + Error Handling

**Goal:** all 5 `/events` endpoints work against PostgreSQL with correct status codes, strict validation, documented in Swagger, and tested.
**Branch:** `feature/event-crud` · **Rubric:** M2 (15), M5, M6, M7, M8
**Learn first:** L2. **Auth is NOT added yet.** Phase 5 adds the token requirement to POST/PUT/DELETE.

Build bottom-up: **model → schema → service → route → test**, one endpoint at a time.

## Step 2.1 — `models.py`: `Event`

Use SQLAlchemy 2.0 typed style (`Mapped[...]`, `mapped_column`). Fields: see [02-architecture.md](../02-architecture.md#data-model).
- `event_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)`
- `max_capacity` with `CheckConstraint("max_capacity > 0")` in `__table_args__`
- `created_at` / `updated_at` with `server_default=func.now()` and `onupdate=func.now()`
- A class docstring, plus a short comment on anything non-obvious.

Since tables come from `create_all`, **changing a model later means dropping the table** in dev:
`psql acme_events -c "DROP TABLE IF EXISTS registrations, events CASCADE;"`, then restart the app. (Stretch: Alembic.)

## Step 2.2 — `schemas.py`

Write `EventBase`, `EventCreate`, `EventUpdate` and `EventRead` from [03-api-spec.md](../03-api-spec.md#schemas-pydantic-in-schemaspy). Requirements:
- Title blank or whitespace-only → 422. Hint: `Field(min_length=1)` plus `str_strip_whitespace=True` in `ConfigDict`, or a `field_validator`.
- `max_capacity: int = Field(gt=0, le=10_000)`
- Past `event_date` on create → 422. A `field_validator` compares with `datetime.now(timezone.utc)`. Also decide what to do with **naive** datetimes (no timezone). Rejecting them or assuming UTC are both fine; write down your choice in a comment.
- `EventRead` gets `model_config = ConfigDict(from_attributes=True)`.
- Add `examples` to `EventCreate` for Swagger.
- `registered_count` / `seats_left` can wait until Phase 3. Leave a `# TODO(phase-3)`.

## Step 2.3 — `services.py`

Domain exceptions first. Keep them HTTP-free:
```python
class EventNotFoundError(Exception):
    """Raised when an event id does not exist."""
```
Then the functions. Each takes `db: AsyncSession` first, has a docstring, and is `async`:
| Function | Does |
|---|---|
| `create_event(db, data: EventCreate) -> Event` | build model from `data.model_dump()`, `add`, `commit`, `refresh` |
| `list_events(db) -> list[Event]` | `select(Event).order_by(Event.event_date)` (Phase 4 adds filters/paging) |
| `get_event(db, event_id) -> Event` | `await db.get(Event, event_id)`; `None` → raise `EventNotFoundError` |
| `update_event(db, event_id, data: EventUpdate) -> Event` | reuse `get_event` (DRY), `setattr` loop over `model_dump()`, commit, refresh |
| `delete_event(db, event_id) -> None` | reuse `get_event`, `await db.delete(obj)`, commit |

## Step 2.4 — `main.py`: routes + exception handlers

- One `@app.exception_handler(EventNotFoundError)` that returns `JSONResponse(status_code=404, content={"detail": str(exc)})`. Routes then need **no try/except**.
- Each route: `tags=["Events"]`, `summary=`, `response_model=`, `status_code=` (201 for POST, 204 for DELETE), `responses={404: {...}}` so Swagger shows the error, and a docstring (FastAPI shows it as the description).
- A route body should be **one line**: `return await services.create_event(db, payload)`.
- DELETE returns nothing: `status_code=204` and `-> None`. With `response_class=Response`, no body is sent.

✅ **Checkpoint:** in Swagger, create → list → get → update → delete → get (404). Then look in the DB:
```bash
psql acme_events -c "SELECT id, title, event_date, max_capacity FROM events;"
```

## Step 2.5 — Tests (`tests/test_events.py`)

Write a test for every *Event management* scenario in [03-api-spec.md](../03-api-spec.md#acceptance-scenarios-gherkin) except the auth ones.
- Use `@pytest.mark.parametrize` for the invalid-data outline. One test function, many cases.
- Make a helper fixture or factory, `make_event(client, **overrides)`, so tests don't repeat payloads (DRY counts in M8 for tests too).
- Build future dates relative to now (`datetime.now(UTC) + timedelta(days=30)`). Hard-coded dates go stale.

✅ **Checkpoint:** `pnpm test` all green; `pnpm lint` clean.

## Step 2.6 — Commits and PR
`feat(events): add Event model` → `feat(events): add event schemas with validation` →
`feat(events): add event service layer and domain errors` → `feat(events): add CRUD endpoints` →
`test(events): cover CRUD, validation and 404 cases` → PR → review → merge.

## Self-check questions
1. Where does the 422 come from? Which line of *your* code produced it? (Trick question: none. Pydantic and FastAPI did.)
2. Why does the service raise `EventNotFoundError` and not `HTTPException(404)`?
3. PUT vs PATCH: which did you build, and why must all fields be sent?

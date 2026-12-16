# Phase 4 — Pagination + Search/Filter (Bonus B1 + B2)

**Goal:** `GET /events?skip=0&limit=10&title=python&date=2026-11-20` works with all filters combined. Pagination is also on `/events/{id}/registrations`.
**Branch:** `feature/pagination-search` · **Rubric:** B1 (3), B2 (3)
**Learn first:** L4.

## Step 4.1 — Generic `Page[T]` schema
```python
class Page[T](BaseModel):          # Python 3.12+ generic syntax; Pydantic v2 supports it
    """A page of results plus the info a client needs to paginate."""
    items: list[T]
    total: int
    skip: int
    limit: int
```
Response models then become `Page[EventRead]` and `Page[RegistrationRead]`.

## Step 4.2 — Query params with bounds (DRY)
Bounds belong on the route params: `skip: int = Query(0, ge=0)`, `limit: int = Query(10, ge=1, le=100)`.
Both list endpoints use them. Share them with a small dependency or an `Annotated` alias instead of copy-paste:
```python
SkipParam = Annotated[int, Query(ge=0, description="Records to skip")]
```
Filters: `title: str | None = Query(None, min_length=1, max_length=200)`, `date: datetime.date | None = None`.
FastAPI parses `2026-11-20` and returns 422 for `2026-13-45`.

> Name clash: a param named `date` hides the `date` type. Import `import datetime as dt` or use `Query(alias="date")` with a different Python name.

## Step 4.3 — Service
`list_events(db, *, skip, limit, title=None, on_date=None) -> tuple[list[Event], int]`
- Build **one** base `select`, add `.where(...)` only for the filters that were given:
  - title → `Event.title.ilike(f"%{title}%")`
  - date → `func.date(Event.event_date) == on_date`. Timezone note: this compares in the DB session's timezone (usually UTC). Mention it in a comment.
- `total` = a count over the **same filtered** query (`select(func.count()).select_from(base.subquery())`)
- `items` = `base.order_by(Event.event_date, Event.id).offset(skip).limit(limit)`. Always order before paginating, or pages are random.

## Step 4.4 — Tests
Every *Pagination and search* scenario, including the bounds (422) and the combined filter.

Commits: `feat(events): add pagination with bounded skip/limit` → `feat(events): filter events by title and date` → `test(events): cover pagination and filters`.

## Self-check
1. Why order before offset/limit?
2. Why must `total` use the filtered query and not all rows?

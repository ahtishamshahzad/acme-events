"""Application entry point: creates the FastAPI app and declares the API endpoints.

Endpoints here are deliberately thin. They receive validated input (Pydantic schemas),
get their dependencies (database session, current user) via ``Depends``, call a single
function in ``services.py``, and return its result. Business rules never live here.

Run locally with ``pnpm dev`` from the repo root, or ``uv run fastapi dev app/main.py``
from ``apps/api``; interactive docs are served at http://127.0.0.1:8000/docs.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated

from fastapi import Depends, FastAPI, Path, Query, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas, services
from app.config import settings
from app.db import engine, get_db, init_db
from app.models import Event, Registration

# Tag descriptions shown as section headers in Swagger UI (/docs).
TAGS_METADATA = [
    {"name": "Events", "description": "Create, read, update and delete company events."},
    {
        "name": "Registrations",
        "description": "Register employees for events, list attendees, cancel registrations.",
    },
    {"name": "Health", "description": "Service liveness check."},
]

# Reusable parameter types, so every endpoint declares them the same way (DRY).
DbSession = Annotated[AsyncSession, Depends(get_db)]
EventId = Annotated[int, Path(ge=1, description="ID of the event.")]
RegistrationId = Annotated[int, Path(ge=1, description="ID of the registration.")]
# Pagination parameters shared by every list endpoint; out-of-range values -> 422.
Skip = Annotated[int, Query(ge=0, description="Number of records to skip.")]
Limit = Annotated[int, Query(ge=1, le=100, description="Maximum records to return (1-100).")]

# Documented error responses, shown in Swagger for the endpoints that can return them.
EVENT_NOT_FOUND_RESPONSE = {
    status.HTTP_404_NOT_FOUND: {"model": schemas.ErrorResponse, "description": "Event not found"}
}
REGISTRATION_NOT_FOUND_RESPONSE = {
    status.HTTP_404_NOT_FOUND: {
        "model": schemas.ErrorResponse,
        "description": "Registration not found",
    }
}
CONFLICT_RESPONSE = {
    status.HTTP_409_CONFLICT: {
        "model": schemas.ErrorResponse,
        "description": "Already registered, event full, or capacity below registrations",
    }
}


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Run setup before the server starts accepting requests, and cleanup after it stops.

    Startup creates any missing database tables; shutdown closes every pooled database
    connection so PostgreSQL is not left with dangling connections.
    """
    await init_db()
    yield
    await engine.dispose()


app = FastAPI(
    title="Acme Corp Event Management API",
    version="0.1.0",
    description=(
        "Internal API for Acme Corp to create and manage company events "
        "and register employees for them."
    ),
    openapi_tags=TAGS_METADATA,
    lifespan=lifespan,
)

# Allow the React frontend (a different origin: localhost:5173) to call this API from
# the browser. Without this the browser blocks the responses (CORS policy).
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Exception handlers: translate domain errors from services.py into HTTP responses.
# Endpoints therefore need no try/except, and services never import HTTP concepts.
# ---------------------------------------------------------------------------


@app.exception_handler(services.NotFoundError)
async def handle_not_found(_request: Request, exc: services.NotFoundError) -> JSONResponse:
    """Return 404 with the error message for any missing resource."""
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})


@app.exception_handler(services.ConflictError)
async def handle_conflict(_request: Request, exc: services.ConflictError) -> JSONResponse:
    """Return 409 for business-rule conflicts (duplicate registration, event full...)."""
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)})


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------


@app.post(
    "/events",
    response_model=schemas.EventRead,
    status_code=status.HTTP_201_CREATED,
    tags=["Events"],
    summary="Create an event",
)
async def create_event(payload: schemas.EventCreate, db: DbSession) -> Event:
    """Create a new event. The date must be in the future and capacity greater than zero."""
    return await services.create_event(db, payload)


@app.get(
    "/events",
    response_model=schemas.Page[schemas.EventRead],
    tags=["Events"],
    summary="List, search and filter events",
)
async def list_events(
    db: DbSession,
    skip: Skip = 0,
    limit: Limit = 10,
    title: Annotated[
        str | None,
        Query(min_length=1, max_length=200, description="Title contains (case-insensitive)."),
    ] = None,
    on_date: Annotated[
        date | None,
        # Exposed as ?date=YYYY-MM-DD; named on_date in Python so it does not shadow `date`.
        Query(alias="date", description="Only events on this day (UTC), e.g. 2027-03-20."),
    ] = None,
) -> services.PageResult[Event]:
    """Return a page of events, soonest first. Filters can be combined with pagination."""
    return await services.list_events(db, skip=skip, limit=limit, title=title, on_date=on_date)


@app.get(
    "/events/{event_id}",
    response_model=schemas.EventRead,
    responses=EVENT_NOT_FOUND_RESPONSE,
    tags=["Events"],
    summary="Get one event",
)
async def get_event(event_id: EventId, db: DbSession) -> Event:
    """Return a single event by its ID."""
    return await services.get_event(db, event_id)


@app.put(
    "/events/{event_id}",
    response_model=schemas.EventRead,
    responses={**EVENT_NOT_FOUND_RESPONSE, **CONFLICT_RESPONSE},
    tags=["Events"],
    summary="Update an event",
)
async def update_event(event_id: EventId, payload: schemas.EventUpdate, db: DbSession) -> Event:
    """Replace all fields of an existing event (every field is required).

    ``max_capacity`` cannot be set below the number of current registrations (409).
    """
    return await services.update_event(db, event_id, payload)


@app.delete(
    "/events/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses=EVENT_NOT_FOUND_RESPONSE,
    tags=["Events"],
    summary="Delete an event",
)
async def delete_event(event_id: EventId, db: DbSession) -> None:
    """Delete an event and all of its registrations. Returns 204 with an empty body."""
    await services.delete_event(db, event_id)


@app.get(
    "/health",
    response_model=schemas.HealthResponse,
    tags=["Health"],
    summary="Check that the API is running",
)
async def health() -> schemas.HealthResponse:
    """Return ``{"status": "ok"}`` when the server is up (used by monitoring and tests)."""
    return schemas.HealthResponse()


# ---------------------------------------------------------------------------
# Registrations
# ---------------------------------------------------------------------------


@app.post(
    "/events/{event_id}/registrations",
    response_model=schemas.RegistrationRead,
    status_code=status.HTTP_201_CREATED,
    responses={**EVENT_NOT_FOUND_RESPONSE, **CONFLICT_RESPONSE},
    tags=["Registrations"],
    summary="Register an employee for an event",
)
async def register_for_event(
    event_id: EventId, payload: schemas.RegistrationCreate, db: DbSession
) -> Registration:
    """Register an employee for an event.

    Fails with 404 if the event does not exist, and 409 if this email is already
    registered for it or the event has no seats left.
    """
    return await services.register_for_event(db, event_id, payload)


@app.get(
    "/events/{event_id}/registrations",
    response_model=schemas.Page[schemas.RegistrationRead],
    responses=EVENT_NOT_FOUND_RESPONSE,
    tags=["Registrations"],
    summary="List an event's registrations",
)
async def list_registrations(
    event_id: EventId, db: DbSession, skip: Skip = 0, limit: Limit = 10
) -> services.PageResult[Registration]:
    """Return a page of the people registered for an event, in registration order."""
    return await services.list_registrations(db, event_id, skip=skip, limit=limit)


@app.delete(
    "/registrations/{registration_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    responses=REGISTRATION_NOT_FOUND_RESPONSE,
    tags=["Registrations"],
    summary="Cancel a registration",
)
async def cancel_registration(registration_id: RegistrationId, db: DbSession) -> None:
    """Cancel a registration, freeing its seat. Returns 204 with an empty body."""
    await services.cancel_registration(db, registration_id)

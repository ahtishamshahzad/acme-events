"""Application entry point: creates the FastAPI app and declares the API endpoints.

Endpoints here are deliberately thin. They receive validated input (Pydantic schemas),
get their dependencies (database session, current user) via ``Depends``, call a single
function in the ``services`` package, and return its result. Business rules never live here.

Run locally with ``pnpm dev`` from the repo root, or ``uv run fastapi dev app/main.py``
from ``apps/api``; interactive docs are served at http://127.0.0.1:8000/docs.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Path, Query, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession

from app import schemas, services
from app.config import settings
from app.db import engine, get_db, init_db
from app.models import Event, Registration, User

# Tag descriptions shown as section headers in Swagger UI (/docs).
TAGS_METADATA = [
    {"name": "Auth", "description": "Sign up, log in to get a bearer token, see who you are."},
    {
        "name": "Events",
        "description": "Browse events publicly; creating, editing and deleting need a token.",
    },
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
# Each one gets its own example(s); otherwise Swagger shows the ErrorResponse model's
# single generic example ("Event 42 not found") under every status code.


def error_response(description: str, **examples: str) -> dict[str, Any]:
    """Build an OpenAPI response entry with named examples of the `detail` message.

    Args:
        description: What the status code means for this endpoint.
        **examples: Example name -> the exact `detail` text the API returns.

    Returns:
        A value for one status code in a route's `responses=` mapping.
    """
    return {
        "model": schemas.ErrorResponse,
        "description": description,
        "content": {
            "application/json": {
                "examples": {
                    name: {"summary": name.replace("_", " "), "value": {"detail": detail}}
                    for name, detail in examples.items()
                }
            }
        },
    }


EVENT_NOT_FOUND_RESPONSE = {
    status.HTTP_404_NOT_FOUND: error_response(
        "Event not found", event_not_found="Event 42 not found"
    )
}
REGISTRATION_NOT_FOUND_RESPONSE = {
    status.HTTP_404_NOT_FOUND: error_response(
        "Registration not found", registration_not_found="Registration 7 not found"
    )
}
UNAUTHORIZED_RESPONSE = {
    status.HTTP_401_UNAUTHORIZED: error_response(
        "Missing, invalid or expired token",
        no_token="Not authenticated",
        bad_or_expired_token="Could not validate credentials",
    )
}
REGISTRATION_CONFLICT_RESPONSE = {
    status.HTTP_409_CONFLICT: error_response(
        "Already registered, or the event is full",
        already_registered="ayesha.khan@acme.com is already registered for event 42",
        event_full="Event 42 is full",
    )
}
CAPACITY_CONFLICT_RESPONSE = {
    status.HTTP_409_CONFLICT: error_response(
        "New capacity is below the current number of registrations",
        capacity_too_low="max_capacity cannot be lower than the 12 existing registrations",
    )
}


# ---------------------------------------------------------------------------
# Authentication dependency
# ---------------------------------------------------------------------------

# Reads "Authorization: Bearer <token>". If the header is missing it answers 401 itself.
# tokenUrl tells Swagger's "Authorize" button where to log in.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


async def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: DbSession) -> User:
    """Return the logged-in user for a protected endpoint (FastAPI dependency).

    Raises ``AuthenticationError`` (→ 401) if the token is invalid or expired.
    """
    return await services.get_user_from_token(db, token)


CurrentUser = Annotated[User, Depends(get_current_user)]
# Added to an endpoint's `dependencies=[...]` when it needs a login but not the user object.
REQUIRE_LOGIN = [Depends(get_current_user)]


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
        "and register employees for them.\n\n"
        "**Authentication:** reading events and registering are public. To create, edit "
        "or delete events, sign up with `POST /auth/register`, then click **Authorize** "
        "and log in with your email (as *username*) and password."
    ),
    openapi_tags=TAGS_METADATA,
    lifespan=lifespan,
)

# Allow the React frontend (a different origin: localhost:5180) to call this API from
# the browser. Without this the browser blocks the responses (CORS policy).
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Exception handlers: translate domain errors from app.services into HTTP responses.
# Endpoints therefore need no try/except, and services never import HTTP concepts.
# ---------------------------------------------------------------------------


@app.exception_handler(services.NotFoundError)
async def handle_not_found(_request: Request, exc: services.NotFoundError) -> JSONResponse:
    """Return 404 with the error message for any missing resource."""
    return JSONResponse(status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)})


@app.exception_handler(services.AuthenticationError)
async def handle_authentication_error(
    _request: Request, exc: services.AuthenticationError
) -> JSONResponse:
    """Return 401; the WWW-Authenticate header tells clients a bearer token is expected."""
    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content={"detail": str(exc)},
        headers={"WWW-Authenticate": "Bearer"},
    )


@app.exception_handler(services.ConflictError)
async def handle_conflict(_request: Request, exc: services.ConflictError) -> JSONResponse:
    """Return 409 for business-rule conflicts (duplicate registration, event full...)."""
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)})


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------


@app.post(
    "/auth/register",
    response_model=schemas.UserRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        status.HTTP_409_CONFLICT: error_response(
            "Email already registered",
            email_taken="An account with email ayesha.khan@acme.com already exists",
        )
    },
    tags=["Auth"],
    summary="Create an account",
)
async def register_user(payload: schemas.UserCreate, db: DbSession) -> User:
    """Sign up with email, full name and password (min 8 characters)."""
    return await services.register_user(db, payload)


@app.post(
    "/auth/login",
    response_model=schemas.Token,
    responses=UNAUTHORIZED_RESPONSE,
    tags=["Auth"],
    summary="Log in and get an access token",
)
async def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()], db: DbSession
) -> schemas.Token:
    """Exchange email + password for a bearer token.

    Sent as **form data** (OAuth2 password flow): put the email in the ``username``
    field. Send the token back as ``Authorization: Bearer <access_token>``.
    """
    user = await services.authenticate_user(db, form.username, form.password)
    return schemas.Token(access_token=services.issue_access_token(user))


@app.get(
    "/auth/me",
    response_model=schemas.UserRead,
    responses=UNAUTHORIZED_RESPONSE,
    tags=["Auth"],
    summary="Get the logged-in user",
)
async def read_current_user(current_user: CurrentUser) -> User:
    """Return the account that the bearer token belongs to."""
    return current_user


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------


@app.post(
    "/events",
    response_model=schemas.EventRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=REQUIRE_LOGIN,
    responses=UNAUTHORIZED_RESPONSE,
    tags=["Events"],
    summary="Create an event",
)
async def create_event(payload: schemas.EventCreate, db: DbSession) -> Event:
    """Create a new event (login required).

    The date must be in the future and include a timezone; capacity must be above zero.
    """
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
    dependencies=REQUIRE_LOGIN,
    responses={
        **UNAUTHORIZED_RESPONSE,
        **EVENT_NOT_FOUND_RESPONSE,
        **CAPACITY_CONFLICT_RESPONSE,
    },
    tags=["Events"],
    summary="Update an event",
)
async def update_event(event_id: EventId, payload: schemas.EventUpdate, db: DbSession) -> Event:
    """Replace all fields of an existing event (login required; every field is required).

    ``max_capacity`` cannot be set below the number of current registrations (409).
    """
    return await services.update_event(db, event_id, payload)


@app.delete(
    "/events/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    dependencies=REQUIRE_LOGIN,
    responses={**UNAUTHORIZED_RESPONSE, **EVENT_NOT_FOUND_RESPONSE},
    tags=["Events"],
    summary="Delete an event",
)
async def delete_event(event_id: EventId, db: DbSession) -> None:
    """Delete an event and all its registrations (login required). Returns 204, no body."""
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
    responses={**EVENT_NOT_FOUND_RESPONSE, **REGISTRATION_CONFLICT_RESPONSE},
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

"""Pydantic schemas — the shape of data going into and out of the API.

Request schemas (``...Create``/``...Update``) validate incoming JSON; invalid data is
rejected with ``422 Unprocessable Entity`` before any endpoint code runs. Response
schemas (``...Read``) control exactly which fields are returned to the client.
"""

from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)

# ---------------------------------------------------------------------------
# Shared
# ---------------------------------------------------------------------------

# A validated email address, lower-cased so comparisons are case-insensitive
# ("Ali@ACME.com" and "ali@acme.com" are the same person). Used for logins and
# for the duplicate-registration rule.
LowerEmail = Annotated[EmailStr, AfterValidator(str.lower)]


class HealthResponse(BaseModel):
    """Response body of ``GET /health``."""

    status: Literal["ok"] = "ok"


class Page[T](BaseModel):
    """One page of a list endpoint, plus what a client needs to request the next page."""

    # from_attributes: built directly from the service layer's PageResult object.
    model_config = ConfigDict(from_attributes=True)

    items: list[T] = Field(description="The records on this page.")
    total: int = Field(description="Number of records matching the filters, on all pages.")
    skip: int = Field(description="How many matching records were skipped.")
    limit: int = Field(description="Maximum number of records per page.")


class ErrorResponse(BaseModel):
    """Body of every error raised by this API (404, 409, 401...)."""

    detail: str = Field(examples=["Event 42 not found"])


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------

EVENT_EXAMPLE = {
    "title": "Python Async Workshop",
    "description": "Hands-on session on asyncio, FastAPI and async SQLAlchemy.",
    "event_date": "2027-03-20T10:00:00+05:00",
    "location": "Conference Room B, Lahore Office",
    "max_capacity": 30,
}


class EventBase(BaseModel):
    """Fields shared by every event schema, with their validation rules."""

    # Strip leading/trailing spaces from every string, so "   " becomes "" and then
    # fails min_length=1 — this is how "title cannot be empty" is enforced.
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=200, description="Event title (not blank).")
    description: str | None = Field(
        default=None, max_length=2000, description="Optional longer description."
    )
    # AwareDatetime rejects dates without a timezone ("2027-03-20T10:00"), because a
    # bare "10:00" is ambiguous (Lahore time? UTC?). Clients must send an offset or "Z".
    event_date: AwareDatetime = Field(description="Start date and time, with timezone.")
    location: str = Field(min_length=1, max_length=200, description="Where it takes place.")
    max_capacity: int = Field(gt=0, le=10_000, description="Maximum number of attendees.")


class EventCreate(EventBase):
    """Request body for ``POST /events``."""

    model_config = ConfigDict(json_schema_extra={"examples": [EVENT_EXAMPLE]})

    @field_validator("event_date")
    @classmethod
    def event_date_must_be_in_future(cls, value: datetime) -> datetime:
        """Reject new events scheduled in the past."""
        if value <= datetime.now(UTC):
            raise ValueError("event_date must be in the future")
        return value


class EventUpdate(EventBase):
    """Request body for ``PUT /events/{id}``.

    PUT replaces the whole event, so every field is required (same rules as create).
    The future-date rule is not applied, so details of a past event can still be fixed.
    """

    model_config = ConfigDict(json_schema_extra={"examples": [EVENT_EXAMPLE]})


class EventRead(EventBase):
    """An event as returned by the API."""

    # from_attributes lets Pydantic read values from an ORM object (event.title, ...).
    model_config = ConfigDict(from_attributes=True)

    id: int
    registered_count: int = Field(description="Number of employees registered.")
    seats_left: int = Field(description="Places still available (max_capacity - registered).")
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Registrations
# ---------------------------------------------------------------------------


class RegistrationCreate(BaseModel):
    """Request body for ``POST /events/{id}/registrations``."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [{"employee_name": "Ayesha Khan", "employee_email": "ayesha.khan@acme.com"}]
        },
    )

    employee_name: str = Field(min_length=1, max_length=120, description="Full name.")
    employee_email: LowerEmail = Field(description="Work email; one registration per event.")


class RegistrationRead(BaseModel):
    """A registration as returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    employee_name: str
    employee_email: str
    registered_at: datetime


# ---------------------------------------------------------------------------
# Users & authentication
# ---------------------------------------------------------------------------


class UserCreate(BaseModel):
    """Request body for ``POST /auth/register``."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [
                {
                    "email": "ayesha.khan@acme.com",
                    "full_name": "Ayesha Khan",
                    "password": "correct-horse-battery",
                }
            ]
        },
    )

    email: LowerEmail = Field(description="Work email, used as the login name.")
    full_name: str = Field(min_length=1, max_length=120)
    # max_length stops absurdly long inputs from making hashing slow (cheap DoS).
    password: str = Field(min_length=8, max_length=128, description="At least 8 characters.")


class UserRead(BaseModel):
    """A user as returned by the API — never includes the password hash."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    created_at: datetime


class Token(BaseModel):
    """Response of ``POST /auth/login``: an OAuth2 bearer access token."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"

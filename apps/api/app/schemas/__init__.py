"""Pydantic schemas — the shape of data going into and out of the API.

Request schemas (``...Create``/``...Update``) validate incoming JSON; invalid data is
rejected with ``422 Unprocessable Entity`` before any endpoint code runs. Response
schemas (``...Read``) control exactly which fields are returned to the client.

One module per area; everything is re-exported here, so ``from app.schemas import
EventCreate`` and ``schemas.EventRead`` keep working.
"""

from app.schemas.common import ErrorResponse, HealthResponse, LowerEmail, Page
from app.schemas.events import EVENT_EXAMPLE, EventBase, EventCreate, EventRead, EventUpdate
from app.schemas.registrations import RegistrationCreate, RegistrationRead
from app.schemas.users import Token, UserCreate, UserRead

__all__ = [
    "EVENT_EXAMPLE",
    "ErrorResponse",
    "EventBase",
    "EventCreate",
    "EventRead",
    "EventUpdate",
    "HealthResponse",
    "LowerEmail",
    "Page",
    "RegistrationCreate",
    "RegistrationRead",
    "Token",
    "UserCreate",
    "UserRead",
]

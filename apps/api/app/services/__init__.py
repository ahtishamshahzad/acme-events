"""Business logic and database operations.

Endpoints in ``main.py`` stay thin: they call one function here and return its result.
Rules such as "no duplicate registrations" live in this package, and problems are
reported by raising domain exceptions (not HTTP errors), which ``main.py`` maps to
status codes. That keeps this layer independent of the web framework and easy to test.

One module per area; everything is re-exported here, so ``services.create_event`` and
``services.NotFoundError`` keep working.
"""

from app.services.events import (
    count_registrations,
    create_event,
    delete_event,
    get_event,
    list_events,
    lock_event,
    update_event,
)
from app.services.exceptions import (
    AuthenticationError,
    CapacityBelowRegistrationsError,
    ConflictError,
    DuplicateRegistrationError,
    EmailAlreadyRegisteredError,
    EventFullError,
    EventNotFoundError,
    InvalidCredentialsError,
    NotFoundError,
    RegistrationNotFoundError,
)
from app.services.pagination import PageResult
from app.services.registrations import cancel_registration, list_registrations, register_for_event
from app.services.users import (
    authenticate_user,
    get_user_from_token,
    issue_access_token,
    register_user,
)

__all__ = [
    "AuthenticationError",
    "CapacityBelowRegistrationsError",
    "ConflictError",
    "DuplicateRegistrationError",
    "EmailAlreadyRegisteredError",
    "EventFullError",
    "EventNotFoundError",
    "InvalidCredentialsError",
    "NotFoundError",
    "PageResult",
    "RegistrationNotFoundError",
    "authenticate_user",
    "cancel_registration",
    "count_registrations",
    "create_event",
    "delete_event",
    "get_event",
    "get_user_from_token",
    "issue_access_token",
    "list_events",
    "list_registrations",
    "lock_event",
    "register_for_event",
    "register_user",
    "update_event",
]

"""Domain exceptions raised by the services.

They describe *what* went wrong in business terms, not HTTP. ``main.py`` maps each
family to a status code in one place: NotFoundError → 404, ConflictError → 409,
AuthenticationError → 401.
"""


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

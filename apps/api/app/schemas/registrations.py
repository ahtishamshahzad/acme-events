"""Request and response schemas for event registrations."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import LowerEmail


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

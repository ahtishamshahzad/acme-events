"""Request and response schemas for user accounts and login."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import LowerEmail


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

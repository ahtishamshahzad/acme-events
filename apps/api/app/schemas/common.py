"""Schemas shared by several endpoints: emails, pagination, errors, health."""

from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field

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

"""Pydantic schemas — the shape of data going into and out of the API.

Request schemas (``...Create``/``...Update``) validate incoming JSON; invalid data is
rejected with ``422 Unprocessable Entity`` before any endpoint code runs. Response
schemas (``...Read``) control exactly which fields are returned to the client.
"""

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    """Response body of ``GET /health``."""

    status: Literal["ok"] = "ok"

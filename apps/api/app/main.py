"""Application entry point: creates the FastAPI app and declares the API endpoints.

Endpoints here are deliberately thin. They receive validated input (Pydantic schemas),
get their dependencies (database session, current user) via ``Depends``, call a single
function in ``services.py``, and return its result. Business rules never live here.

Run locally with ``pnpm dev`` from the repo root, or ``uv run fastapi dev app/main.py``
from ``apps/api``; interactive docs are served at http://127.0.0.1:8000/docs.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import schemas
from app.config import settings
from app.db import engine, init_db

# Tag descriptions shown as section headers in Swagger UI (/docs).
TAGS_METADATA = [
    {"name": "Health", "description": "Service liveness check."},
]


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


@app.get(
    "/health",
    response_model=schemas.HealthResponse,
    tags=["Health"],
    summary="Check that the API is running",
)
async def health() -> schemas.HealthResponse:
    """Return ``{"status": "ok"}`` when the server is up (used by monitoring and tests)."""
    return schemas.HealthResponse()

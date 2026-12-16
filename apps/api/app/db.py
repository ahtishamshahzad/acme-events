"""Database connection and session management (SQLAlchemy 2.0, fully async).

This module owns three things:

* the async **engine** — a pool of connections to PostgreSQL through the ``asyncpg`` driver;
* the **session factory** — creates one ``AsyncSession`` (a unit of work) per request;
* the declarative ``Base`` class that every ORM model in the ``models`` package inherits from.

Everything is async, so while one request waits for PostgreSQL the server can keep
handling other requests instead of blocking.
"""

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

# One engine for the whole application. It keeps a pool of open connections and hands
# them out to sessions. `echo=True` would print every SQL statement (handy for debugging).
engine = create_async_engine(settings.database_url, echo=False)

# Factory that creates sessions bound to the engine.
# expire_on_commit=False: after commit(), keep the loaded attribute values on our objects.
# With the default (True) SQLAlchemy would reload them lazily on next access, and a lazy
# load is a hidden database call that async code cannot make implicitly (MissingGreenlet).
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    """Base class for all ORM models; collects their table definitions in ``metadata``."""


async def get_db() -> AsyncIterator[AsyncSession]:
    """Provide a database session to a request (FastAPI dependency).

    Used as ``db: AsyncSession = Depends(get_db)``. FastAPI runs the code up to ``yield``
    before the endpoint, passes the session in, and resumes after the response is sent:
    the ``async with`` block then closes the session and returns its connection to the pool,
    even if the endpoint raised an error.

    Yields:
        An open ``AsyncSession`` for the duration of a single request.
    """
    async with AsyncSessionLocal() as session:
        yield session


async def init_db() -> None:
    """Create all tables that do not exist yet.

    ``create_all`` is synchronous SQLAlchemy code, so it is executed through
    ``run_sync`` on an async connection. Existing tables are left untouched (it does not
    migrate columns — drop the table in development after changing a model).
    """
    # Import models so their classes register on Base.metadata before create_all runs.
    from app import models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

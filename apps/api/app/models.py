"""SQLAlchemy ORM models — one class per database table.

Every model inherits from :class:`app.db.Base`, which is how ``init_db`` knows which
tables to create. Phase 3 adds ``Registration`` and Phase 5 ``User``.
"""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Event(Base):
    """A company event (product launch, workshop, team building, conference...)."""

    __tablename__ = "events"
    __table_args__ = (
        # Pydantic already rejects capacity <= 0; the database enforces it too, so bad
        # data cannot get in through any other path (scripts, manual SQL, future bugs).
        CheckConstraint("max_capacity > 0", name="ck_events_max_capacity_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    # timezone=True -> PostgreSQL "timestamptz": stored in UTC, no ambiguity across zones.
    # Indexed because events are sorted and filtered by date.
    event_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    location: Mapped[str] = mapped_column(String(200))
    max_capacity: Mapped[int]
    # Timestamps are filled in by the database itself (server_default) and refreshed by
    # SQLAlchemy on every UPDATE (onupdate).
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    def __repr__(self) -> str:
        """Readable representation for logs and debugging."""
        return f"<Event id={self.id} title={self.title!r}>"

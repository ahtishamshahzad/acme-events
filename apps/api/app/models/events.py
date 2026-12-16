"""The ``events`` table: company events and their live registration count."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, String, Text, func, select
from sqlalchemy.orm import Mapped, column_property, mapped_column, relationship

from app.db import Base
from app.models.registrations import Registration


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

    # One event has many registrations. passive_deletes=True: when an event is deleted,
    # let PostgreSQL remove its registrations (ON DELETE CASCADE) instead of SQLAlchemy
    # loading them first — loading them would be a hidden query, which async code forbids.
    registrations: Mapped[list["Registration"]] = relationship(
        back_populates="event", cascade="all, delete-orphan", passive_deletes=True
    )

    # Computed, not stored: a correlated sub-query, so every SELECT of events also returns
    # "how many registrations does this event have" in the same round trip to the database.
    registered_count: Mapped[int] = column_property(
        select(func.count(Registration.id))
        .where(Registration.event_id == id)
        .correlate_except(Registration)
        .scalar_subquery()
    )

    @property
    def seats_left(self) -> int:
        """Number of places still available."""
        return self.max_capacity - self.registered_count

    def __repr__(self) -> str:
        """Readable representation for logs and debugging."""
        return f"<Event id={self.id} title={self.title!r}>"

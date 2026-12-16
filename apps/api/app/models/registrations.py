"""The ``registrations`` table: an employee's place at an event."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

if TYPE_CHECKING:  # only for type hints; importing it for real would be circular
    from app.models.events import Event


class Registration(Base):
    """An employee's place at an event."""

    __tablename__ = "registrations"
    __table_args__ = (
        # Business rule "an employee cannot register for the same event twice", enforced
        # by the database as a last line of defence against simultaneous requests.
        UniqueConstraint("event_id", "employee_email", name="uq_registrations_event_email"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # ON DELETE CASCADE: deleting an event deletes its registrations in the database.
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id", ondelete="CASCADE"), index=True)
    employee_name: Mapped[str] = mapped_column(String(120))
    # Stored lower-case (see RegistrationCreate) so "Ali@Acme.com" == "ali@acme.com".
    employee_email: Mapped[str] = mapped_column(String(254))
    registered_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    event: Mapped["Event"] = relationship(back_populates="registrations")

    def __repr__(self) -> str:
        """Readable representation for logs and debugging."""
        return f"<Registration id={self.id} event_id={self.event_id} {self.employee_email!r}>"

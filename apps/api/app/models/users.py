"""The ``users`` table: employee accounts that can log in and manage events."""

from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class User(Base):
    """An Acme employee account that can log in and manage events."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Unique + indexed: it is the login name and is looked up on every login.
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    # Only the Argon2 hash is stored — never the password itself.
    hashed_password: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self) -> str:
        """Readable representation for logs and debugging (no password hash)."""
        return f"<User id={self.id} email={self.email!r}>"

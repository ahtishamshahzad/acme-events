"""SQLAlchemy ORM models — one class per database table, one module per table.

Every model inherits from :class:`app.db.Base`, which is how ``init_db`` knows which
tables to create. Importing this package registers all of them, and lets the rest of
the app keep writing ``from app.models import Event``.
"""

from app.models.events import Event
from app.models.registrations import Registration
from app.models.users import User

__all__ = ["Event", "Registration", "User"]

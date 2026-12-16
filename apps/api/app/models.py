"""SQLAlchemy ORM models — one class per database table.

Phase 2 adds ``Event``, Phase 3 ``Registration`` and Phase 5 ``User``. Every model
inherits from :class:`app.db.Base`, which is how ``init_db`` knows which tables to create.
"""

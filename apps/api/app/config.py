"""Application settings, loaded from environment variables and the ``.env`` file.

Keeping configuration here (instead of hard-coding values in the code) means the same
code can run against a local database, a test database, or a production server just by
changing environment variables. Secrets such as database passwords never enter git.
"""

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# apps/api/.env — resolved from this file's location so it is found no matter which
# directory the app or the tests are started from.
ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


class Settings(BaseSettings):
    """Typed application configuration.

    Each attribute maps to an environment variable with the same name in upper case
    (``database_url`` <- ``DATABASE_URL``). Pydantic validates the values at startup, so
    a missing or malformed setting fails fast with a clear error.
    """

    model_config = SettingsConfigDict(env_file=ENV_FILE, env_file_encoding="utf-8")

    # Async SQLAlchemy URL, e.g. postgresql+asyncpg://user:password@localhost:5432/acme_events
    database_url: str
    # Separate database used only by the test suite; it is wiped on every test run.
    test_database_url: str
    # Browser origins allowed to call the API (the Vite dev server by default).
    cors_origins: list[str] = ["http://localhost:5180"]

    # JWT signing key. No default on purpose: the app refuses to start without one.
    # Generate with `openssl rand -hex 32`; min_length guards against weak keys.
    jwt_secret_key: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=60, gt=0)


# A single shared instance, imported wherever settings are needed.
settings = Settings()

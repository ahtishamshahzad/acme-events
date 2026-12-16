# Phase 1 — Backend Foundation (uv, FastAPI, async DB, pytest)

**Goal:** `pnpm dev` starts FastAPI at http://127.0.0.1:8000/docs. A `/health` route works, the app connects to
PostgreSQL asynchronously at startup, and one passing pytest test exists.
**Branch:** `feature/backend-setup` · **Rubric:** M1, B4, B5 groundwork
**Learn first:** L1 and L6.

## Step 1.1 — Create the Python project with uv

```bash
git switch -c feature/backend-setup
cd apps/api
uv init --app --python 3.13 --name acme-events-api .
rm -f main.py hello.py            # uv's sample file; our code lives in app/
mkdir app tests && touch app/__init__.py tests/__init__.py
```

Add dependencies. Read what each one is for before you run the commands:
```bash
uv add "fastapi[standard]" "sqlalchemy[asyncio]" asyncpg pydantic-settings "pydantic[email]"
uv add --dev pytest pytest-asyncio httpx ruff
```
| Package | Why |
|---|---|
| `fastapi[standard]` | FastAPI + uvicorn + the `fastapi dev` CLI |
| `sqlalchemy[asyncio]` + `asyncpg` | async ORM + async PostgreSQL driver (B4) |
| `pydantic-settings` | reads `.env` into a typed `Settings` object |
| `pydantic[email]` | `EmailStr` validation |
| `pytest`, `pytest-asyncio`, `httpx` | async API tests |
| `ruff` | linter + formatter, so PEP 8 is enforced for you (M8) |

> **Later change (slim requirements):** `fastapi[standard]` also pulls in the FastAPI Cloud CLI, Sentry, OpenTelemetry exporters, Jinja2 and more, which this API never uses. It was replaced with plain `fastapi` + `uvicorn` + `python-multipart` (runtime), and `fastapi-cli` moved to the dev group so `fastapi dev` still works. `requirements.txt` went from 70 to 28 packages.

Add the tool config to `pyproject.toml`:
```toml
[tool.ruff]
line-length = 100
target-version = "py313"

[tool.ruff.lint]
select = ["E", "F", "I", "UP", "B", "D"]   # D = docstring rules → forces docstrings (M8)
ignore = ["D203", "D213"]

[tool.ruff.lint.per-file-ignores]
"tests/*" = ["D"]

[tool.pytest.ini_options]
asyncio_mode = "auto"
asyncio_default_fixture_loop_scope = "session"
asyncio_default_test_loop_scope = "session"   # exists in pytest-asyncio 1.x
testpaths = ["tests"]
pythonpath = ["."]                             # so tests can `import app`
```
> Classic async-test error: *"Task … attached to a different loop"*. It means your engine and your tests run on
> different event loops. Fix it by giving them the same loop scope. Read pytest-asyncio's "event loop scope" how-to
> for your installed version (`uv pip show pytest-asyncio`).

## Step 1.2 — `config.py` (settings)

Write a `Settings(BaseSettings)` class with the fields in `.env.example` (see [02-architecture.md](../02-architecture.md#configuration)),
`model_config = SettingsConfigDict(env_file=".env")`, and a module-level `settings = Settings()`.
Create `.env.example` (committed) and copy it to `.env` (ignored) with your real values.

> Hint: `CORS_ORIGINS: list[str]`. pydantic-settings parses the JSON list from the env var.
> For now `JWT_SECRET_KEY` can be any string. Generate a real one in Phase 5 with `openssl rand -hex 32`.

## Step 1.3 — `db.py` (the async heart, B4)

What it must contain. Write it yourself from the SQLAlchemy asyncio docs:
1. Module docstring explaining the file's job.
2. `engine = create_async_engine(settings.DATABASE_URL, echo=False)`
3. `AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)`. Find out *why* `expire_on_commit=False` matters in async code.
4. `class Base(DeclarativeBase): """..."""`
5. `async def get_db() -> AsyncIterator[AsyncSession]:` opens a session with `async with`, `yield`s it, and is closed automatically. This is the FastAPI dependency.
6. `async def init_db()` uses `async with engine.begin() as conn: await conn.run_sync(Base.metadata.create_all)`.

## Step 1.4 — `main.py` (app + health)

- Module docstring.
- A **lifespan** function (`@asynccontextmanager`) that awaits `init_db()` on startup and `engine.dispose()` on shutdown. Read the FastAPI "Lifespan Events" page.
- `app = FastAPI(title="Acme Corp Event Management API", version="1.0.0", description=..., lifespan=lifespan, openapi_tags=[...])`
- `CORSMiddleware` with `settings.CORS_ORIGINS`
- `GET /health` with `tags=["Health"]`, a `summary=`, and a docstring. It returns `{"status": "ok"}`.

Also create empty-but-documented `models.py`, `schemas.py`, `services.py` (module docstring only; `security.py` comes in Phase 5) so the structure is visible from day 1.

✅ **Checkpoint**
```bash
cd ../.. && pnpm dev          # from the repo root
# open http://127.0.0.1:8000/docs → /health → Try it out → 200
```
If it fails to connect, check the `DATABASE_URL` user name and that Postgres is running (`brew services list`).

## Step 1.5 — Test infrastructure (`tests/conftest.py`)

You need these fixtures. Design them yourself; the [L6 docs](../01-learning-path.md#l6--testing-before-the-first-test-in-phase-1-2-h) show every piece:
1. A **test engine** on `settings.TEST_DATABASE_URL`, so tests never touch your real data.
2. A session-scoped fixture that `drop_all` + `create_all` once per test run.
3. A per-test cleanup so every test starts empty. The simplest option: `TRUNCATE ... RESTART IDENTITY CASCADE` on all tables after each test.
4. An `override_get_db` that yields sessions from the test engine. Register it with `app.dependency_overrides[get_db] = override_get_db`.
5. A `client` fixture: `httpx.AsyncClient(transport=ASGITransport(app=app), base_url="http://test")`.

> Gotcha: the app's lifespan calls `init_db()` on the **real** engine. `ASGITransport` does not run the lifespan, which is fine here because your fixture creates the tables in the test DB.

`tests/test_health.py`:
```python
async def test_health_returns_ok(client):
    ...  # GET /health → assert 200 and body
```

✅ **Checkpoint:** `pnpm test` at the root → 1 passed. `pnpm lint` → clean (fix any docstring complaints).

## Step 1.6 — Commits and PR

Suggested commits, one per step:
`build(api): init uv project with fastapi and async sqlalchemy` →
`feat(api): add settings loaded from .env` →
`feat(api): add async engine, session dependency and Base` →
`feat(api): add app entrypoint with lifespan, CORS and health check` →
`test(api): add async test client and isolated test database`

PR → Claude review → you merge.

## Self-check questions
1. What happens, step by step, when a request uses `Depends(get_db)`?
2. Why `asyncpg` and not `psycopg2`?
3. Why does the test suite use a separate database, and how does the override swap it in?

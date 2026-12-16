# Acme Events: Corporate Event Management API

A REST API for **Acme Corp's internal event system**: employees create and manage events (product launches, workshops, team building, conferences), register attendees, and track registrations. It is built with **FastAPI + PostgreSQL** (async SQLAlchemy 2.0) and comes with a **React + HeroUI** frontend that demonstrates every endpoint.

![Events list in the web app](docs/screenshots/ui-01-events-list.png)

## Demo video

▶️ **[Watch the demo](TODO-add-link)**: structure, database, business logic, every endpoint in Swagger, tests and the frontend. ([Script](docs/demo-video/script.md))

## Features

**Mandatory**
- Event CRUD: `POST/GET /events`, `GET/PUT/DELETE /events/{id}`
- Registrations: `POST/GET /events/{id}/registrations`, `DELETE /registrations/{id}`
- Business rules:
  - no duplicate registration (**409**)
  - no registration beyond capacity (**409**)
  - no registration for a missing event (**404**)
- Pydantic validation (**422**): empty title, invalid or past date, a date without a timezone, capacity ≤ 0, missing fields, bad email
- Correct status codes: 200, 201, 204, 401, 404, 409, 422
- Swagger / OpenAPI docs at <http://127.0.0.1:8000/docs>: a summary and description on every route, the error responses each route can return with real examples, and an Authorize button

**Bonus (all five)**
- **Pagination:** `skip` / `limit` on both list endpoints, returned as `{items, total, skip, limit}`
- **Search and filtering:** `GET /events?title=python&date=2026-12-23`. The title match is case-insensitive and treats `%` and `_` literally; the date filter covers a whole UTC day.
- **JWT authentication:**
  - create, update and delete events require a token
  - viewing events and registering stay public
  - passwords are hashed with Argon2
- **Async database:** async SQLAlchemy 2.0 engine and sessions with asyncpg; every query is awaited
- **pytest:** 89 tests against a real PostgreSQL test database, including concurrent-registration race tests

**Extra**
- Race-safe capacity check: a row lock on the event, plus a database `UNIQUE` constraint as a safety net
- `ON DELETE CASCADE` from events to registrations
- A frontend in `apps/web`: search, filters, pagination, register/cancel, login/signup, create/edit/delete

## Tech stack

| Layer | Choice |
|-------|--------|
| API | Python 3.13, FastAPI 0.168, SQLAlchemy 2.1 (async) + asyncpg, Pydantic v2 + pydantic-settings |
| Auth | PyJWT (HS256), pwdlib with Argon2, OAuth2 password flow |
| Database | PostgreSQL 14+ |
| Tests and quality | pytest + pytest-asyncio + httpx `ASGITransport`, ruff (lint + format + docstring rules) |
| Python tooling | [uv](https://docs.astral.sh/uv/) (`pyproject.toml` + `uv.lock`); `requirements.txt` exported for pip |
| Frontend | Vite 8, React 19, TypeScript, HeroUI v3 + Tailwind CSS v4, TanStack Query 5, React Router 8 |
| Monorepo | Turborepo + pnpm workspaces |

## Project structure

```
acme-events/
├── apps/
│   ├── api/                     # FastAPI backend (the assignment)
│   │   ├── app/
│   │   │   ├── config.py        # settings loaded from .env (pydantic-settings)
│   │   │   ├── db.py            # async engine, session factory, Base, get_db dependency
│   │   │   ├── models/          # SQLAlchemy models, one module per table
│   │   │   │   ├── users.py · events.py · registrations.py
│   │   │   │   └── __init__.py  # re-exports User, Event, Registration
│   │   │   ├── schemas/         # Pydantic request/response schemas + validation rules
│   │   │   │   ├── common.py    # emails, pagination envelope, error body, health
│   │   │   │   ├── events.py · registrations.py · users.py
│   │   │   │   └── __init__.py  # re-exports every schema
│   │   │   ├── services/        # business logic + database operations
│   │   │   │   ├── exceptions.py   # domain exceptions (→ 404 / 409 / 401 in main.py)
│   │   │   │   ├── pagination.py   # PageResult
│   │   │   │   ├── events.py · registrations.py · users.py
│   │   │   │   └── __init__.py     # re-exports every function and exception
│   │   │   ├── security.py      # password hashing, JWT create/decode
│   │   │   └── main.py          # FastAPI app: routes, auth dependency, error handlers
│   │   ├── tests/               # pytest suite (conftest.py = fixtures, test DB)
│   │   ├── scripts/seed_demo.py # demo data for the video / manual testing
│   │   ├── pyproject.toml       # dependencies (uv) + ruff + pytest config
│   │   ├── requirements.txt     # pip-compatible export of the dependencies
│   │   └── .env.example         # copy to .env
│   └── web/                     # React + HeroUI frontend (optional demo client)
│       └── src/ (pages/, components/, hooks/, lib/, auth/)
├── docs/
│   ├── screenshots/             # Swagger UI + web app screenshots
│   ├── ai-usage/                # AI tools, prompts, chat history, what I wrote myself
│   ├── demo-video/              # demo video script and runbook
│   └── project-management/      # plan, architecture, API spec, phases, progress
├── package.json · pnpm-workspace.yaml · turbo.json
```

**How the API files work together:** a request arrives in `main.py`. FastAPI validates the body and parameters with the `schemas` models (failures → 422) and gives the route a database session from `db.py` (and, for protected routes, the current user). The route makes **one** call into `services`. The service contains all the logic: it queries the `models` tables and raises domain exceptions such as `EventNotFoundError` or `EventFullError`. `main.py` turns those exceptions into HTTP responses (404, 409, 401) in a single place, so the routes contain no `if`s and no SQL.

**Why folders instead of single files:** these are the same five layers as the Bookstore project (`db`, `models`, `schemas`, `services`, `main`), but `models`, `schemas` and `services` are *packages* with one module per area (events, registrations, users). This keeps each file small and focused. Every package's `__init__.py` re-exports its contents, so code still imports them the classic way: `from app.models import Event`, `services.register_for_event(...)`.

## Prerequisites

| Tool | Version used | Install (macOS / Homebrew) |
|------|--------------|----------------------------|
| PostgreSQL | 14+ | `brew install postgresql@14 && brew services start postgresql@14` |
| uv | 0.13 | `brew install uv`, or `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Python | 3.13 | installed automatically by uv (`uv python install 3.13`) |
| Node.js + pnpm | Node 22+, pnpm 9 | `brew install node && corepack enable` *(only for the frontend / Turborepo)* |

On Linux or Windows, install PostgreSQL from <https://www.postgresql.org/download/> and uv from its docs.

## Database setup

```bash
createdb acme_events          # the app's database
createdb acme_events_test     # a separate, disposable database for the tests

cd apps/api
cp .env.example .env
```

Edit `apps/api/.env`:
- `DATABASE_URL` / `TEST_DATABASE_URL`: your PostgreSQL user. Homebrew usually uses your macOS username with no password: `postgresql+asyncpg://<username>@localhost:5432/acme_events`.
- `JWT_SECRET_KEY`: generate one with `openssl rand -hex 32`. The app refuses to start without a key of at least 32 characters.

The tables are created automatically when the app starts. There are no migrations, as in the Bookstore project.

**Optional demo data:** 12 upcoming events, 15 registrations, and the login `demo@acme.com` / `demo-pass-123`, all created through the same service functions the API uses:
```bash
pnpm --filter api seed          # only if the database has no events yet
pnpm --filter api seed:reset    # ⚠️ wipes users, events and registrations first
# without pnpm: cd apps/api && uv run python -m scripts.seed_demo [--reset]
```

## Run

**Option A: everything with Turborepo (API + web app)**
```bash
pnpm install
pnpm dev
```
- API docs (Swagger UI): <http://127.0.0.1:8000/docs>
- Web app: <http://localhost:5180> (Vite proxies `/api/*` to the API)

**Option B: only the API, with uv**
```bash
cd apps/api
uv sync                               # creates .venv and installs the locked dependencies
uv run fastapi dev app/main.py        # auto-reload; or: uv run fastapi run app/main.py
```

**Option C: only the API, with pip**
```bash
cd apps/api
python3.13 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
fastapi dev app/main.py
```

### Using the protected endpoints
1. `POST /auth/register` with `{"email", "full_name", "password"}` (password: 8+ characters).
2. In Swagger, click **Authorize** and enter your **email as the username** plus your password. Swagger calls `POST /auth/login` and keeps the token.
3. `POST`, `PUT` and `DELETE /events` now work. Without a token they return **401**.

With curl:
```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:8000/auth/login \
  -d "username=you@acme.com&password=your-password" | python3 -c "import json,sys;print(json.load(sys.stdin)['access_token'])")
curl -X POST http://127.0.0.1:8000/events -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"title":"Python Workshop","event_date":"2027-01-20T10:00:00+05:00","location":"Room 2","max_capacity":25}'
```

## Running the tests

The tests use the real PostgreSQL **test** database (`TEST_DATABASE_URL`). Each run drops and recreates its tables, and every test starts from empty tables.

```bash
pnpm test                       # via Turborepo
# or
cd apps/api && uv run pytest -v
```

Expected result:
```
tests/test_auth.py ......................                                [ 24%]
tests/test_events.py ............................                        [ 56%]
tests/test_health.py .                                                   [ 57%]
tests/test_pagination_search.py .................                        [ 76%]
tests/test_registrations.py .....................                        [100%]

============================== 89 passed in 7.24s ==============================
```

| File | Tests | Covers |
|------|------:|--------|
| `test_events.py` | 28 | CRUD success paths, 404s, every validation rule (422), timezone handling, capacity-below-registrations 409 |
| `test_registrations.py` | 21 | register / list / cancel, duplicate 409 (case-insensitive email), full 409, missing event 404, cascade delete, **concurrent registrations never overbook** |
| `test_auth.py` | 22 | register/login/me, wrong password, expired / tampered / `alg=none` tokens → 401, protected vs public routes |
| `test_pagination_search.py` | 17 | skip/limit bounds, `total`, title search (incl. `%`/`_` literals), date filter, combined filters |
| `test_health.py` | 1 | the health check |

Linting: `pnpm lint` runs ruff (style, imports, bugbear, pyupgrade, **docstrings**) on the API and oxlint on the web app.

## API endpoints

| Method | Path | Auth | Success | Errors |
|--------|------|:----:|---------|--------|
| POST | `/auth/register` | – | 201 user | 409 email taken, 422 |
| POST | `/auth/login` | – | 200 `{access_token, token_type}` | 401 wrong credentials, 422 |
| GET | `/auth/me` | 🔒 | 200 user | 401 |
| POST | `/events` | 🔒 | 201 event | 401, 422 |
| GET | `/events?skip&limit&title&date` | – | 200 `{items, total, skip, limit}` | 422 |
| GET | `/events/{id}` | – | 200 event | 404 |
| PUT | `/events/{id}` | 🔒 | 200 event | 401, 404, 409 capacity below registrations, 422 |
| DELETE | `/events/{id}` | 🔒 | 204 (its registrations are deleted too) | 401, 404 |
| POST | `/events/{id}/registrations` | – | 201 registration | 404, 409 duplicate, 409 full, 422 |
| GET | `/events/{id}/registrations?skip&limit` | – | 200 `{items, total, skip, limit}` | 404 |
| DELETE | `/registrations/{id}` | – | 204 | 404 |
| GET | `/health` | – | 200 `{status: "ok"}` | – |

An event response also includes `registered_count` and `seats_left`. Full request and response details: [`docs/project-management/03-api-spec.md`](docs/project-management/03-api-spec.md) and Swagger.

## Swagger UI screenshots

Every request below was executed in Swagger UI against the running API ([all screenshots](docs/screenshots/)):

| # | Screenshot | Shows |
|---|-----------|-------|
| 1 | [overview](docs/screenshots/01-swagger-overview.png) | all endpoints grouped by tag; 🔒 on protected ones |
| 2 | [register 201](docs/screenshots/02-auth-register-201.png) | create an account |
| 3 | [create 401](docs/screenshots/03-events-create-401-no-token.png) | creating an event without a token is rejected |
| 4 | [Authorize](docs/screenshots/04-authorize-dialog.png) | OAuth2 password login in Swagger |
| 5 | [me 200](docs/screenshots/05-auth-me-200.png) | the current user from the token |
| 6 | [create 201](docs/screenshots/06-events-create-201.png) | event created |
| 7 | [create 422](docs/screenshots/07-events-create-422-validation.png) | empty title, no timezone, capacity 0 |
| 8 | [list 200](docs/screenshots/08-events-list-200-search-pagination.png) | `?title=python&skip=0&limit=5` |
| 9 | [get 404](docs/screenshots/09-events-get-404.png) | missing event |
| 10 | [register 201](docs/screenshots/10-registrations-create-201.png) | attendee registered |
| 11 | [duplicate 409](docs/screenshots/11-registrations-create-409-duplicate.png) | same email in different case |
| 12 | [full 409](docs/screenshots/12-registrations-create-409-full.png) | capacity reached |
| 13 | [registrations 200](docs/screenshots/13-registrations-list-200.png) | paginated attendee list |
| 14 | [update 200](docs/screenshots/14-events-update-200.png) | event updated |
| 15 | [cancel 204](docs/screenshots/15-registrations-cancel-204.png) | registration cancelled |
| 16 | [delete 204](docs/screenshots/16-events-delete-204.png) | event deleted |
| 17 | [get 404 after delete](docs/screenshots/17-events-get-after-delete-404.png) | it is really gone |

## Key design decisions

- **Layered structure (Bookstore pattern):** routes → services → models. Business rules live only in the `services` package, so they are unit-testable and the routes stay one line each.
- **Domain exceptions instead of `HTTPException` in services:** services raise `EventNotFoundError`, `DuplicateRegistrationError` and so on; one handler per family in `main.py` maps them to 404 / 409 / 401. Services don't know about HTTP.
- **Race-safe capacity:** two people booking the last seat at the same moment could both pass a simple "count < capacity" check. `register_for_event` locks the event row (`SELECT … FOR UPDATE`), so registrations for one event are processed one at a time. A test fires concurrent requests and asserts that nobody is overbooked; it failed when the lock was removed.
- **Duplicates enforced twice:** a service check gives a friendly message, and a `UNIQUE(event_id, employee_email)` constraint guarantees correctness even under concurrency. Emails are lower-cased before saving, so `A@x.com` equals `a@x.com`.
- **Timezone-aware dates:** `event_date` must include a timezone (`AwareDatetime`) and is stored as `TIMESTAMPTZ`, so "10:00" is never ambiguous. The future-date rule applies only on create, so a past event can still be edited.
- **Derived seat counts:** `registered_count` is a SQL subquery (`column_property`) and `seats_left` is computed from it, so the counts are never stale.
- **Pagination envelope:** `{items, total, skip, limit}` lets clients show "page 2 of 5" without a second request.
- **Auth:**
  - JWT (HS256, 60-minute expiry), with a required `exp` / `sub` and an algorithm allow-list
  - Argon2 password hashing
  - the same error and timing for an unknown email and a wrong password, so accounts can't be enumerated
- **Frontend token storage:** localStorage, for simplicity. The trade-off is XSS exposure; production would prefer an httpOnly cookie. The UI only hides buttons; the API is the real guard.

## Git workflow

`main` is the stable branch. Every feature was built on its own branch and merged through a pull request with a merge commit:

| PR | Branch | Feature |
|----|--------|---------|
| #1 | `chore/monorepo-setup` | Turborepo + pnpm workspace |
| #2 | `feature/backend-setup` | uv project, async DB, health check, pytest |
| #3 | `feature/event-crud` | event CRUD + validation + error handling |
| #4 | `feature/registrations` | registrations + business rules |
| #5 | `feature/pagination-search` | pagination, title search, date filter |
| #6 | `feature/jwt-auth` | JWT authentication |
| #7 | `feature/frontend-setup` | Vite + React + HeroUI scaffold |
| #8 | `feature/frontend-events` | events list, search, detail page |
| #9 | `feature/frontend-registrations` | register / cancel in the UI |
| #10 | `feature/frontend-auth` | login, signup, event management UI |
| #11 | `docs/submission` | README, requirements.txt, screenshots, AI usage docs |
| #12 | `docs/demo-video` | demo data seed script + video script |
| #13 | `refactor/api-domain-packages` | split models / schemas / services into per-area packages |

See the history with `git log --oneline --graph`.

## AI usage

AI tools were used for this assignment. Full disclosure, as the brief requires, is in [`docs/ai-usage/`](docs/ai-usage/):
[tools and models](docs/ai-usage/tools-and-models.md) · [prompts](docs/ai-usage/prompts.md) · [chat history](docs/ai-usage/chat-history/) · [what I wrote myself](docs/ai-usage/what-i-wrote-myself.md)

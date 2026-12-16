# Acme Events — Self-Build Plan (FastAPI + PostgreSQL + Vite/React/HeroUI, Turborepo)

> **You write every line of code.** These docs tell you *what* to build, *why*, *what to learn first*,
> and *how to check you got it right*. When stuck, ask Claude to **review** or **explain**, not to write it.

## How to use this plan

1. Read [01-learning-path.md](01-learning-path.md) once. Do the learning block listed at the top of each phase before you start that phase.
2. Read [02-architecture.md](02-architecture.md) and [03-api-spec.md](03-api-spec.md). They are your blueprint and your test list.
3. Work through the phases **in order**. Each phase is one or more git branches and pull requests (PRs).
4. At the end of each phase: run the **checkpoint**, answer the **self-check questions** out loud (this is your demo-video practice), open a PR, ask Claude to review, then **you** merge.
5. Tick the boxes in [progress.md](progress.md).

## Phases

| # | Phase | Branch(es) | Rubric hit | Est. |
|---|-------|-----------|-----------|------|
| 0 | [Tools, Git, monorepo skeleton](phases/phase-0-setup.md) | `chore/monorepo-setup` | M9 | 0.5 day |
| 1 | [Backend foundation (uv, FastAPI, async DB, pytest)](phases/phase-1-backend-foundation.md) | `feature/backend-setup` | M1, B4 | 1 day |
| 2 | [Event CRUD + validation + errors](phases/phase-2-event-crud.md) | `feature/event-crud` | M2, M5, M6, M8 | 1.5 days |
| 3 | [Registrations + business rules](phases/phase-3-registrations.md) | `feature/registrations` | M3, M4, M6 | 1.5 days |
| 4 | [Pagination + search/filter](phases/phase-4-pagination-search.md) | `feature/pagination-search` | B1, B2 | 0.5 day |
| 5 | [JWT authentication](phases/phase-5-jwt-auth.md) | `feature/jwt-auth` | B3, M6 (401) | 1.5 days |
| 6 | [Frontend (Vite + React + HeroUI)](phases/phase-6-frontend.md) | `feature/frontend-setup`, `feature/frontend-events`, `feature/frontend-registrations`, `feature/frontend-auth` | M12 (demo) | 3 days |
| 7 | [Docs, Swagger polish, submission](phases/phase-7-submission.md) | `docs/submission` | M7, M10, M11 | 1 day |
| 8 | [Demo video](phases/phase-8-demo-video.md) | — | M12 | 0.5 day |

Tests (B5) are written **inside** every backend phase, not at the end. Async DB (B4) is the default from Phase 1.

**Total ≈ 11–12 working days.** If your deadline is tighter, skip the frontend extras in Phase 6 first. Never skip the tests or the Git hygiene: they are graded.

## Rubric → where it is earned

| ID | Criterion | Marks | Earned in |
|----|-----------|------:|-----------|
| M1 | Structure: db/models/schemas/services/main | 10 | Phase 1 (layout), every phase (thin routes) |
| M2 | Event CRUD | 15 | Phase 2 |
| M3 | Registration endpoints | 8 | Phase 3 |
| M4 | Business rules (409 / 409 / 404) | 7 | Phase 3 |
| M5 | Pydantic validation | 10 | Phases 2, 3 |
| M6 | Status codes and errors | 8 | Phases 2, 3, 5 |
| M7 | OpenAPI docs (tags, summaries, examples) | 5 | Phases 2–5, polished in Phase 7 |
| M8 | Code quality (docstrings, comments, PEP 8) | 10 | Every phase (`ruff` enforces) |
| M9 | Git: feature branches, meaningful commits | 10 | Every phase |
| M10 | README + requirements.txt | 4 | Phase 7 |
| M11 | Swagger screenshots + AI usage docs | 3 | Phase 7 |
| M12 | Demo video | 10 | Phase 8 (frontend helps here) |
| B1–B5 | Pagination, search, JWT, async, pytest | 20 | Phases 1, 4, 5 + tests everywhere |

## Decisions already made (change them if you disagree)

- **Monorepo:** Turborepo + pnpm workspaces. `apps/api` (Python, uv) and `apps/web` (Vite React). The Python app joins Turbo through a small `package.json` whose scripts call `uv`.
- **Python 3.13** via uv. FastAPI, SQLAlchemy 2.0 **async** + `asyncpg`, Pydantic v2, `pydantic-settings`, PyJWT, `pwdlib[argon2]`, pytest + `pytest-asyncio` + `httpx`, `ruff`.
- **Tables are created with `Base.metadata.create_all`** at startup (as in the Bookstore project). Alembic is an optional stretch goal.
- **All routes stay in `main.py`** (the class structure). Two extra small files are allowed: `config.py` (settings) and `security.py` (JWT and password hashing).
- **Services raise domain exceptions**, and `main.py` turns them into HTTP errors. Services never import `HTTPException`.
- **Registration is public:** the employee gives a name and email. Only event create, update and delete need a token, as the brief says.
- **List endpoints return an envelope** `{items, total, skip, limit}` so the frontend can paginate.
- **Frontend:** React + TypeScript, HeroUI v3 (Tailwind v4), React Router, TanStack Query. A Vite dev proxy sends `/api` to FastAPI.

## Working with Claude on this project

- "Explain X before I start Phase N." → concept help
- "Review my branch `feature/event-crud` against phase-2.md." → code review, no rewrites
- "My test fails with … what should I look at?" → debugging hints
- Save every prompt and chat. Phase 7 needs them for the **AI usage** submission (see `docs/ai-usage/`).

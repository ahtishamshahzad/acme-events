# Learning Path

Learn **just enough, just before you need it**. Each block lists what to read, a tiny exercise, and the
question you should be able to answer afterwards. Do the exercises in a scratch folder (`~/scratch`), **not** in the project.

---

## L0 — Before Phase 0: tooling (≈2 h)

| Topic | Read | Exercise | You can answer… |
|---|---|---|---|
| uv | https://docs.astral.sh/uv/getting-started/ → "Projects" guide | `uv init hello && cd hello && uv add requests && uv run main.py` | What do `pyproject.toml` and `uv.lock` do? Why `uv run` instead of activating a venv? |
| pnpm workspaces | https://pnpm.io/workspaces | — | What does `pnpm-workspace.yaml` list? |
| Turborepo | https://turborepo.com/docs (Getting started → "Configuring tasks") | — | What is `dependsOn`, `persistent`, `cache: false`? |
| Git branching | https://learngitbranching.js.org (levels 1–4) | finish levels | Branch vs commit vs merge? What is a PR? |

## L1 — Before Phase 1: FastAPI + async basics (≈4 h)

| Topic | Read | You can answer… |
|---|---|---|
| Python type hints | https://fastapi.tiangolo.com/python-types/ | What does `list[str] \| None` mean? |
| async/await | https://fastapi.tiangolo.com/async/ | Why is `await` needed for DB calls? What blocks the event loop? |
| FastAPI first steps | Tutorial: First Steps, Path Params, Query Params, Request Body | Where do path, query and body params come from? |
| Dependencies | Tutorial → Dependencies (+ "Dependencies with yield") | How does `Depends(get_db)` give each request its own session and close it? |
| Settings | https://fastapi.tiangolo.com/advanced/settings/ | Why must secrets live in `.env` and not in code? |
| SQLAlchemy 2.0 async | https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html (Synopsis – ORM) | What are `create_async_engine`, `async_sessionmaker`, `AsyncSession`? |
| SQLAlchemy ORM declarative | https://docs.sqlalchemy.org/en/20/orm/quickstart.html | What are `Mapped[...]` and `mapped_column(...)`? |
| PostgreSQL basics | `psql` → `\l`, `\c db`, `\dt`, `\d events`, `SELECT * FROM events;` | How do I check what my API saved? |

**Exercise:** in scratch, build one `GET /ping` that returns `{"pong": true}` and see it in `/docs`.

## L2 — Before Phase 2: Pydantic + CRUD (≈3 h)

| Topic | Read | You can answer… |
|---|---|---|
| Pydantic models | https://docs.pydantic.dev/latest/concepts/models/ | What happens when validation fails? (FastAPI → 422) |
| Field constraints | https://docs.pydantic.dev/latest/concepts/fields/ | `Field(min_length=1, gt=0)` |
| Validators | https://docs.pydantic.dev/latest/concepts/validators/ (`field_validator`) | How do I reject a whitespace-only title? |
| `from_attributes` | Pydantic "Arbitrary class instances" / `ConfigDict(from_attributes=True)` | How does an ORM object become JSON? |
| Response models & status codes | FastAPI Tutorial → Response Model, Response Status Code, Handling Errors | Why `status_code=201` on POST, `204` on DELETE? |
| SQLAlchemy select | https://docs.sqlalchemy.org/en/20/tutorial/data_select.html | `await session.execute(select(Event).where(...))`, `.scalars().all()`, `session.get()` |
| HTTP semantics | MDN: HTTP status codes 200/201/204/401/404/409/422 | When is it 409 and when is it 422? |

## L3 — Before Phase 3: relations, constraints, transactions (≈2 h)

- SQLAlchemy relationships, `ForeignKey(ondelete="CASCADE")`, `UniqueConstraint`
- `IntegrityError` (sqlalchemy.exc) and why the **database** is the last line of defence against duplicates
- Row locking: `select(...).with_for_update()`. Why two people taking the last seat at the same time is a real bug.
- FastAPI → Handling Errors → "Install custom exception handlers" (`@app.exception_handler`)

## L4 — Before Phase 4: query building (≈1 h)

- `Query(ge=0, le=100)` validation for query params
- `ilike` (case-insensitive partial match), `func.count()`, `.offset().limit()`, `func.date(column) == some_date`

## L5 — Before Phase 5: auth (≈3 h)

- https://fastapi.tiangolo.com/tutorial/security/ (all pages up to and including "OAuth2 with Password (and hashing), Bearer with JWT tokens")
- https://jwt.io/introduction: header, payload, signature. A JWT is **signed, not encrypted**.
- Password hashing vs encryption; why Argon2 (`pwdlib`)
- OWASP FastAPI cheat sheet (auth section): https://cheatsheetseries.owasp.org/cheatsheets/FastAPI_Security_Cheat_Sheet.html

## L6 — Testing (before the first test in Phase 1, ≈2 h)

- pytest basics: https://docs.pytest.org/en/stable/getting-started.html, fixtures, `conftest.py`
- FastAPI async tests: https://fastapi.tiangolo.com/advanced/async-tests/ (`httpx.AsyncClient` + `ASGITransport`)
- FastAPI → Testing → "Testing Dependencies with Overrides" (`app.dependency_overrides`)
- pytest-asyncio: `asyncio_mode = "auto"`, fixture loop scope

## L7 — Before Phase 6: frontend (≈4 h, less if you know React)

| Topic | Read |
|---|---|
| React (if new) | https://react.dev/learn (Describing the UI, Adding Interactivity, Managing State) |
| Vite | https://vite.dev/guide/ + `server.proxy` |
| HeroUI v3 | https://heroui.com/docs/react/getting-started (Vite framework guide). v3 needs **Tailwind v4** and **no Provider** |
| Tailwind v4 | https://tailwindcss.com/docs/installation/using-vite |
| React Router | https://reactrouter.com (declarative / library mode) |
| TanStack Query | https://tanstack.com/query/latest/docs/framework/react/quick-start (`useQuery`, `useMutation`, `invalidateQueries`) |
| CORS | MDN "CORS". Why the browser blocks `localhost:5180` → `127.0.0.1:8000`, and how a dev proxy avoids it |

## Understanding check (practice for the demo video)

By the end you should be able to explain, without notes:
1. The life of `POST /events/3/registrations`: route → dependency → service → DB → response/exception.
2. Why business logic lives in `services.py` and not in `main.py`.
3. How the capacity rule stays correct when two requests arrive at the same moment.
4. What is inside a JWT, how it is checked, and why reading events stays public.
5. Why the tests use a separate database, and how `dependency_overrides` swaps it in.
6. How Turborepo runs the API and the web app with one command.

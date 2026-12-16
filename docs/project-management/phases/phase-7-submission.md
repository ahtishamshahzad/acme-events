# Phase 7 — Docs, Swagger Polish, Submission Pack

**Branch:** `docs/submission` · **Rubric:** M7 (5), M8 (10), M10 (4), M11 (3)

## 7.1 Swagger polish (M7): check every endpoint
- [ ] `openapi_tags` with a description for Auth, Events, Registrations, Health
- [ ] each route: `summary`, docstring description, `response_model`, `status_code`, `responses={...}` for its errors (401/404/409)
- [ ] `examples` on the Create schemas, and `description=` on query params
- [ ] the app `description` explains the auth flow ("click Authorize, use your email as username")

## 7.2 Code-quality sweep (M8)
- [ ] `pnpm lint` clean (the ruff `D` rules guarantee docstrings)
- [ ] comments explain **why** (row lock, cascade, unique constraint, naive-datetime choice), not what
- [ ] no logic in routes: scan `main.py` for `if`/`select`
- [ ] no duplicated payloads in tests (fixtures/factories)
- [ ] no secrets in git: `git log -p | grep -i secret` shows only `.env.example`

## 7.3 `requirements.txt` (M10)
The brief asks for it even though uv uses `pyproject.toml`/`uv.lock`:
```bash
pnpm --filter api requirements     # runs uv export → apps/api/requirements.txt
```
Test it: `python3 -m venv /tmp/rq && /tmp/rq/bin/pip install -r apps/api/requirements.txt`. It should install cleanly.
Regenerate it whenever you add a dependency.

## 7.4 Root `README.md` (M10): a newcomer must succeed without asking you
Sections:
1. Project overview + feature list (mandatory + bonus) + screenshot of the UI
2. Tech stack and monorepo layout (copy the tree from 02-architecture.md)
3. Prerequisites (uv, Node, pnpm, PostgreSQL) with install commands
4. Database setup (`createdb acme_events`, `createdb acme_events_test`, the `.env` from `.env.example`)
5. Run: `pnpm install` → `pnpm dev` → URLs (API docs, web)
   **Without** Node/Turbo: `cd apps/api && uv sync && uv run fastapi dev app/main.py`. Also show the pip path: `pip install -r requirements.txt && fastapi dev app/main.py`.
6. **Running tests**: `pnpm test` or `cd apps/api && uv run pytest -v`, with an example of passing output
7. API endpoint table (from 03-api-spec.md) + auth how-to
8. Design decisions (layers, domain exceptions, row lock, envelope pagination, token storage)
9. Git workflow used (branch list) + link to the AI usage docs

## 7.5 Swagger screenshots (M11) → `docs/screenshots/`
One per endpoint, success **and** a key failure: 201 create, 200 list with filters, 404, 409 duplicate, 409 full, 422 validation, 401 no token, Authorize dialog, 204 delete.
Name them in order: `01-auth-register.png`, `02-auth-login.png`, … and embed them in the README.

## 7.6 AI usage documentation (M11) → `docs/ai-usage/`
- `tools-and-models.md`: Claude Code (CLI), model Claude Opus 5.5, plugins/skills used (e.g. the ai-core project-orchestrator), settings (`.claude/settings.json` if any)
- `prompts.md`: every prompt you sent, in order, with a date and a one-line purpose
- `chat-history/`: export the full conversations (Claude Code: `/export`, or copy the transcript)
- `what-i-wrote-myself.md`: honest notes. Claude produced the plan and reviews; you wrote the code. List concepts you learned.

## 7.7 Final git hygiene (M9)
`git log --oneline --graph --all` should show many feature branches merged into `main` with meaningful messages. Every PR merged, nothing left unmerged.
Tag the release: `git tag v1.0.0 && git push --tags`.

# Progress Tracker

Tick a box only when its checkpoint passes **and** the PR is merged.

## Phase 0 — Setup
- [x] Tools verified, Python 3.13 installed by uv
- [x] `acme_events` + `acme_events_test` databases created
- [x] Public GitHub repo, `main` pushed
- [x] Turborepo skeleton merged (`chore/monorepo-setup`)

## Phase 1 — Backend foundation (`feature/backend-setup`)
- [x] uv project + deps + ruff/pytest config
- [x] config.py, db.py (async), main.py with lifespan + /health
- [x] conftest.py with test DB + 1 passing test
- [x] PR merged

## Phase 2 — Event CRUD (`feature/event-crud`)
- [x] Event model, schemas with validation
- [x] services + domain errors + handlers
- [x] 5 endpoints documented in Swagger
- [x] tests: CRUD, 404, 422 outline — all green
- [x] PR merged

## Phase 3 — Registrations (`feature/registrations`)
- [x] Registration model + unique constraint + cascade
- [x] 3 business rules with row lock
- [x] 3 endpoints + registered_count/seats_left
- [x] tests incl. duplicate, full, 404 (+ concurrency stretch)
- [x] PR merged

## Phase 4 — Pagination & search (`feature/pagination-search`)
- [x] Page[T] envelope, bounded skip/limit on both list endpoints
- [x] title (ilike) + date filters, combinable
- [x] tests — PR merged

## Phase 5 — JWT (`feature/jwt-auth`)
- [x] User model, hashing, token helpers
- [x] register/login/me; events CUD protected
- [x] tests (401, expired, tampered, hashed) — PR merged

## Phase 6 — Frontend
- [x] `feature/frontend-setup` merged (pnpm dev runs both apps)
- [x] `feature/frontend-events` merged
- [x] `feature/frontend-registrations` merged
- [x] `feature/frontend-auth` merged

## Phase 7 — Submission (`docs/submission`)
- [x] Swagger polish, lint clean
- [x] requirements.txt generated + tested
- [x] README complete
- [x] screenshots in docs/screenshots
- [ ] AI usage docs in docs/ai-usage (drafted; still needed: chat export + my own "what I learned")
- [ ] tag v1.0.0

## Phase 8 — Demo video
- [x] demo data seed script + video script/runbook (`docs/demo-video/script.md`)
- [ ] recorded, uploaded, linked in README
- [ ] repo link + video submitted

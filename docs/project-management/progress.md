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
- [ ] Event model, schemas with validation
- [ ] services + domain errors + handlers
- [ ] 5 endpoints documented in Swagger
- [ ] tests: CRUD, 404, 422 outline — all green
- [ ] PR merged

## Phase 3 — Registrations (`feature/registrations`)
- [ ] Registration model + unique constraint + cascade
- [ ] 3 business rules with row lock
- [ ] 3 endpoints + registered_count/seats_left
- [ ] tests incl. duplicate, full, 404 (+ concurrency stretch)
- [ ] PR merged

## Phase 4 — Pagination & search (`feature/pagination-search`)
- [ ] Page[T] envelope, bounded skip/limit on both list endpoints
- [ ] title (ilike) + date filters, combinable
- [ ] tests — PR merged

## Phase 5 — JWT (`feature/jwt-auth`)
- [ ] User model, hashing, token helpers
- [ ] register/login/me; events CUD protected
- [ ] tests (401, expired, tampered, hashed) — PR merged

## Phase 6 — Frontend
- [ ] `feature/frontend-setup` merged (pnpm dev runs both apps)
- [ ] `feature/frontend-events` merged
- [ ] `feature/frontend-registrations` merged
- [ ] `feature/frontend-auth` merged

## Phase 7 — Submission (`docs/submission`)
- [ ] Swagger polish, lint clean
- [ ] requirements.txt generated + tested
- [ ] README complete
- [ ] screenshots in docs/screenshots
- [ ] AI usage docs in docs/ai-usage
- [ ] tag v1.0.0

## Phase 8 — Demo video
- [ ] recorded, uploaded, linked in README
- [ ] repo link + video submitted

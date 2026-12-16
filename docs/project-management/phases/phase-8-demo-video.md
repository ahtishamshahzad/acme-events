# Phase 8 — Demo Video (M12, 10 marks)

Target **10–15 minutes**. Record your screen and voice (QuickTime → New Screen Recording, or OBS). Show your face if allowed. Rehearse once.

| # | Segment (brief requirement) | Show | ~min |
|---|---|---|---|
| 1 | Introduction & purpose | README top, the Acme scenario, the feature list | 1 |
| 2 | Project structure | the monorepo tree, `turbo.json`, why uv + pnpm; in `apps/api/app`, what each file does | 2 |
| 3 | Database integration | `db.py` (async engine, `get_db`), `models.py`, then `psql` → `\dt`, `\d registrations` (unique constraint) | 1.5 |
| 4 | Important functions / business logic | `register_for_event` line by line: lock → duplicate → capacity → IntegrityError net; domain exceptions → handlers | 2.5 |
| 5 | App running | `pnpm dev` starts both apps | 0.5 |
| 6 | Test ALL endpoints in Swagger | follow your screenshot order, including 401/404/409/422 | 3 |
| 7 | Tests | `uv run pytest -v`, all green; show one test file briefly | 1 |
| 8 | Key decisions | layers, async, row lock, envelope pagination, JWT form login, token storage tradeoff | 1.5 |
| 9 | Frontend | browse → search → register → duplicate error → full event → login → create/edit/delete | 2 |

Tips: use the self-check answers from each phase as your script. Seed a few realistic events first ("Python Async Workshop", "Q4 Product Launch") so the demo looks real.
Upload as unlisted YouTube or Drive and put the link in the README.

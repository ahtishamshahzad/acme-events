# Demo Video: Script and Runbook

**Target length:** 12–15 minutes. The brief makes the video **mandatory**, and it must show that I *understand* the code. That matters most in segments 2, 4 and 8.

The script below is a guide, **not** something to read word for word. Say it in your own words; the 🎙 lines are only there so you don't get stuck. Each segment lists what to **show** (🖥) and what to **say** (🎙).

---

## Before recording (10 minutes)

1. **Reset the demo data:**
   ```bash
   pnpm --filter api seed:reset
   ```
   This creates 12 upcoming events, 15 registrations, and the login `demo@acme.com` / `demo-pass-123`. The IDs used below come from this seed:
   - **#4** Python Async Workshop (6/25)
   - **#6** Hiking Day (3/3, **full**)
   - **#8** Q1 Product Launch (4/200)
   - **#10** Leadership Offsite (1/2, **one seat left**)
2. **Start everything:** `pnpm dev`. Wait until both "Uvicorn running" and the Vite URL appear.
3. **Open these tabs in this order:**
   1. GitHub repo
   2. VS Code with `apps/api/app/` open
   3. Terminal
   4. <http://127.0.0.1:8000/docs>
   5. <http://localhost:5180>
4. **Set up your tools:**
   - Editor: font size 16+.
   - Terminal: font size 16+.
   - Browser zoom: 125%.
   - Close notifications (macOS Focus mode on).
5. **Record:** QuickTime → File → New Screen Recording (pick your microphone under Options), or use OBS. Do one rehearsal first.

> If anything goes wrong while recording, stop, run `pnpm --filter api seed:reset`, and redo that segment. You can cut the segments together afterwards.

---

## 1. Introduction (≈1 min)

🖥 GitHub repo page → scroll the README: title, screenshot, feature list.

🎙 "Hi, I'm ‹name›. This is my Assignment 1: a Corporate Event Management API for Acme Corp. Employees can create and manage company events (product launches, workshops, team building) and register for them. The backend is FastAPI with PostgreSQL. I implemented all the mandatory features and all five bonus features: pagination, search and filtering, JWT authentication, async database access, and pytest. I also built a React frontend to show how a real client uses the API."

---

## 2. Project structure (≈2 min)

🖥 VS Code explorer: the root, then `apps/`, then `apps/api/app/`. Briefly open `turbo.json` and `apps/api/pyproject.toml`.

🎙 "It's a monorepo managed by Turborepo with pnpm workspaces. `apps/api` is the backend and `apps/web` is the frontend; one `pnpm dev` starts both. For Python I used **uv**: dependencies are in `pyproject.toml` with a lock file, and I export `requirements.txt` for people who use pip."

🎙 Then, file by file in `apps/api/app`, the same structure as the Bookstore project:
- **`db.py`:** the async database engine, the session factory and the `get_db` dependency.
- **`models/`:** the SQLAlchemy tables, one file each: `users.py`, `events.py`, `registrations.py`.
- **`schemas/`:** the Pydantic models that validate requests and shape responses, again one file per area, plus `common.py` for shared pieces like the pagination envelope.
- **`services/`:** all business logic and database queries, one file per area, plus `exceptions.py` for the domain errors.
- **`main.py`:** only the routes, which call one service function each.
- Plus **`config.py`** for settings from `.env`, and **`security.py`** for password hashing and JWTs.

🎙 "It's the same five layers as the Bookstore project. I split models, schemas and services into folders with one file per area, so each file stays small. Each folder's `__init__.py` re-exports everything, so the rest of the code still imports `from app.models import Event`." 

🎙 "The flow is: a request hits a route in `main.py`. FastAPI validates it with a schema and injects a database session. The route calls a service, and the service talks to the models. If something is wrong, the service raises an exception like `EventNotFoundError`, and one handler in `main.py` turns it into a 404. So my routes have no ifs and no SQL."

🖥 Show that in `main.py`: the `create_event` route (around line 258), then `handle_not_found` (around line 175).

---

## 3. Database integration (≈1.5 min)

🖥 `db.py` lines 22–48, then `models/registrations.py` (Registration, line 15) and `models/events.py` (Event, line 12).

🎙 "`create_async_engine` with the asyncpg driver means every query is awaited, and the server never blocks while waiting for PostgreSQL. `get_db` gives each request its own session and closes it afterwards. The tables are created on startup in the `lifespan` function."

🎙 On the models:
- "A registration has a foreign key to its event with `ON DELETE CASCADE`, so deleting an event deletes its registrations in the database."
- "There's a `UNIQUE(event_id, employee_email)` constraint, so the database itself refuses duplicates."
- "`registered_count` is a SQL subquery, so the seat count is always calculated live, never stored and never out of date."

🖥 Terminal:
```bash
psql acme_events -c '\dt'
psql acme_events -c '\d registrations'
psql acme_events -c 'select id, title, max_capacity from events order by id limit 5'
```
🎙 "Here are the three tables, the unique constraint, the cascade foreign key, and the real rows."

---

## 4. Business logic: `register_for_event` (≈2.5 min, the most important segment)

🖥 `services/registrations.py`: `register_for_event` (line 18), and `lock_event` in `services/events.py` (line 81) when you mention the lock.

🎙 Walk through it top to bottom:
1. "**Rule 1, the event must exist.** `lock_event` loads it with `SELECT … FOR UPDATE`. If it doesn't exist, that's `EventNotFoundError`, which becomes 404. The lock is the important part: if two people try to book the last seat at the same moment, the second request waits here until the first one commits."
2. "**Rule 2, no duplicates.** I check whether this email is already registered for this event. The schema already lower-cased the email, so `Ayesha@ACME.com` and `ayesha@acme.com` count as the same person. A duplicate is a 409."
3. "**Rule 3, capacity.** I count registrations with a fresh query *after* taking the lock, so I see anything committed while I was waiting. If it's full, that's a 409."
4. "Then I insert and commit; the commit also releases the lock. The `except IntegrityError` is a safety net: if a duplicate somehow got past my check, the database's unique constraint catches it and I still return a clean 409."

🎙 "Without the lock, two requests could both read '1 seat left' and both insert. I wrote a test where five people try to book an event with two seats at exactly the same moment. Exactly two must get 201 and three must get 409. When I removed the lock as an experiment, three got in for two seats and the test failed. With the lock, it passes every time."

🖥 Optional: show `test_simultaneous_registrations_never_exceed_capacity` in `tests/test_registrations.py`.

---

## 5. The app running (≈0.5 min)

🖥 The terminal where `pnpm dev` runs: both apps' logs.

🎙 "One command, `pnpm dev`, runs the API on port 8000 and the web app on 5180, through Turborepo."

---

## 6. Testing every endpoint in Swagger (≈3 min)

🖥 <http://127.0.0.1:8000/docs>. Follow the same order as the screenshots in `docs/screenshots/`:

| Step | Do | Point out |
|------|----|-----------|
| a | Scroll the page | endpoints grouped by tag, lock icons on the protected ones, each response documented |
| b | `GET /events`, with `title=python`, `limit=5` | `{items, total, skip, limit}`: total is 2 |
| c | `GET /events/999` | **404** "Event 999 not found" |
| d | `POST /events` **without** logging in | **401**: viewing is public, changing data needs a token |
| e | **Authorize** → `demo@acme.com` / `demo-pass-123` | "This calls `POST /auth/login` with form data and gets a JWT; Swagger now sends it as a Bearer header" |
| f | `GET /auth/me` | **200**, the user from the token |
| g | `POST /events` with the example body | **201**; note the new id, plus `registered_count: 0` and `seats_left` |
| h | `POST /events` with `"title": ""`, `"max_capacity": 0`, and a date without a timezone | **422** with three errors, each naming its field |
| i | `POST /events/10/registrations` with a new person | **201**: Leadership Offsite is now 2/2 |
| j | The same again with a different email | **409** "Event 10 is full" |
| k | `POST /events/4/registrations` with `AYESHA.KHAN@acme.com` | **409** already registered (case-insensitive) |
| l | `GET /events/4/registrations` | paginated attendee list |
| m | `PUT /events/{your id}` with a new title | **200** |
| n | `DELETE /registrations/{id from step i}` | **204**, and the seat is free again |
| o | `DELETE /events/{your id}`, then `GET` it | **204**, then **404** |

🎙 Name each status code out loud as it appears: "201 Created", "409 Conflict", and so on.

---

## 7. Automated tests (≈1 min)

🖥 Terminal: `cd apps/api && uv run pytest -v`. Scroll the green list. Then open `tests/conftest.py` for 10 seconds.

🎙 "89 tests, all passing. They run against a separate PostgreSQL test database: `conftest.py` creates the tables once and truncates them after every test, so each test starts clean. They cover every endpoint, every validation rule, the three business rules, the concurrency case, and auth edge cases like expired and tampered tokens."

---

## 8. Key decisions (≈1.5 min)

🎙 Pick 4–5 of these and explain *why*:
- **Layers and domain exceptions:** services don't know about HTTP; one handler per error type maps them to status codes.
- **Async:** non-blocking database access; one session per request through dependency injection.
- **Row lock plus unique constraint:** correctness under concurrency, explained in segment 4.
- **Timezone-aware dates:** the API rejects "2027-03-20T10:00" without a zone, because "10:00" in which timezone? Dates are stored as `TIMESTAMPTZ`.
- **Pagination envelope:** returning `total` lets the client show "page 2 of 5" without a second request.
- **JWT:**
  - login uses the standard OAuth2 password form, which is why Swagger's Authorize button works
  - the token expires after 60 minutes
  - passwords are hashed with Argon2
  - a wrong email and a wrong password get the same message, so nobody can test which accounts exist
- **Trade-off I'd change in production:** the frontend keeps the token in localStorage, which is simple but readable by injected scripts; an httpOnly cookie would be safer.

---

## 9. Frontend (≈2 min)

🖥 <http://localhost:5180>:
1. **List page:** search "python", which shows 2 events. Clear it, pick a date, then go to page 2.
2. **Open #10 Leadership Offsite** (back to 1/2 after the reset in step n). Register someone: a toast appears and the seat count updates live. The event now shows **Full** and the form is disabled.
3. **Open #4 Python Async Workshop.** Register `ayesha.khan@acme.com` again: the warning "already registered" comes straight from the API's 409.
4. **Cancel** an attendee: a confirmation dialog, then the seat is freed.
5. **Log in** (`demo@acme.com`) → **New event** → create it → **Edit** → **Delete** (the dialog mentions the registrations that go with it).
6. **Log out:** the New event / Edit / Delete buttons disappear.

🎙 "The frontend only calls the same API. It uses TanStack Query: after a registration it marks the event's data as stale and refetches, so every screen updates without manual state. The UI hides buttons for visitors, but the real protection is the API's 401."

---

## Closing (≈15 s)

🎙 "That's the project: a layered FastAPI and PostgreSQL API with all the required and bonus features, 89 passing tests, and a frontend. Everything is on GitHub with one feature branch per feature, and the AI usage is documented in `docs/ai-usage`. Thank you."

---

## After recording

- [ ] Upload the video as **Unlisted** on YouTube (or Google Drive with "anyone with the link").
- [ ] Put the link in the README's **Demo video** section.
- [ ] `pnpm --filter api seed:reset` if you want clean data again.

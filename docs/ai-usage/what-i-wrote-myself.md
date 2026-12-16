# What I did myself, and what the AI did

The brief allows AI as a learning and development assistant if its use is transparent.
This is an honest account. The original plan was for me to write the code with Claude only
guiding me. Early on (prompt 8 in [prompts.md](prompts.md)) I changed that and asked Claude
Code to **write the files itself**, phase by phase, while I reviewed and directed.

## What Claude Code (Claude Opus 5.5) did

- Read the brief and rubric and wrote the plan, learning path, architecture and API spec (`docs/project-management/`).
- Wrote the code of both apps and the tests: `apps/api` (`config.py`, `db.py`, `models/`, `schemas/`, `services/`, `security.py`, `main.py`, `tests/`) and `apps/web`.
- Ran the tooling (uv, pnpm, pytest, ruff, oxlint, git, gh), tested every phase against the real database and in a real browser, and fixed the bugs it found.
- Wrote the commit messages, PR descriptions, this README, and the Swagger screenshots (executed in Swagger UI through browser automation).
- After each phase, gave me a walkthrough, self-check questions and the decisions to explain in the demo video.

## What I did

- Chose the stack and constraints: FastAPI + PostgreSQL with **uv**, a **Turborepo** monorepo, a **Vite + React + HeroUI** frontend.
- Installed and set up the tools on my machine, and created `.claude/settings.json` myself.
- Set the working rules: commits under my own name and email, work in the main checkout, every feature on its own branch through a PR.
- Asked for the API to be reorganised into `models/`, `schemas/` and `services/` folders, one file per area.
- Reviewed each pull request, ran the apps and tests locally, and decided when each one was merged into `main`.
- Approved the one history rewrite (fixing the author of the first commit).

## What I learned / can explain

> ✍️ **To fill in myself, in my own words, before submitting.** This section is what the
> "Understand your code" rule is about. The self-check questions at the end of every
> phase in the chat history are a good guide. For example:
>
> - How a request flows through `main.py` → `schemas/` → `services/` → `models/`, and why routes contain no logic
> - Why `register_for_event` locks the event row, and what the concurrency test proves
> - Why duplicates are checked in code **and** by a `UNIQUE` constraint
> - What `async`/`await` changes for database calls, and what `AsyncSession` and `get_db` do
> - How the JWT flow works: login → token → `Authorization: Bearer` → `get_current_user` → 401
> - Why event dates must include a timezone
> - How the pytest fixtures give every test a clean database
> - How the frontend keeps seat counts up to date (TanStack Query invalidation)

## Where to check

- Every prompt: [prompts.md](prompts.md)
- The full conversation: [chat-history/](chat-history/)
- Tools, models and settings: [tools-and-models.md](tools-and-models.md)

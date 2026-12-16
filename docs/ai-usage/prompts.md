# AI Prompts Log

Every prompt I sent to Claude Code (Claude Opus 5.5) for this assignment, in order.
All were sent on **2026-12-16**, in one Claude Code session (continued across context resets).
The complete conversation, including Claude's answers, is in [chat-history/](chat-history/).

| # | Prompt (verbatim, typos included) | What happened |
|---|-----------------------------------|---------------|
| 1 | `/ai-core:project-orchestrator` + the full assignment text + "hi gpt i am new in python fast api so please create a complete plan that i do for this must incudle learning and all setup for this setup with uv and must include frontend also with vite react hero ui also instead of work it self guide me in evey step i will do my self review pdf Assignment-03-Corporate-Event-Management-FastAPI Assignment-03-Grading-Rubric-FastAPI.xlsx - Rubric and redy baci plan use trubo monorepo architure also" | Claude read the brief and rubric PDFs and wrote the plan in `docs/project-management/` (learning path, architecture, API spec, 9 phases) |
| 2 | "let's start phase 0" | Walked me through tool installation (uv, Node, pnpm, PostgreSQL) |
| 3 | "run you self" | Claude ran the Phase 0 setup commands itself |
| 4 | "yes create acme-events repo and push" | Created the public GitHub repo and pushed |
| 5 | "make sure eveything commit with my name and email" | Configured the repo's git identity |
| 6 | "<my git name> <my email>" *(redacted here; same as in the commit history)* | — |
| 7 | "yes rewrite and force push" | Fixed the author of the first commit (approved force-push) |
| 8 | "create the files yourself and open the PR" | From here on Claude wrote the code for each phase and opened a PR (#1 monorepo setup) |
| 9 | "continue" | — |
| 10 | "wokr in codebase not worktee" | Switched to editing the main checkout |
| 11 | "continue" | — |
| 12 | "done" | (after I created `.claude/settings.json` myself in the terminal) |
| 13 | "merge and back to main" | Merged PR #1 |
| 14 | "yes start please" | Phase 1, backend foundation → PR #2 |
| 15 | "merge and back t main" | Merged PR #2 |
| 16 | "start next" | Phase 2, event CRUD → PR #3 |
| 17 | "merge and back to main" | Merged PR #3 |
| 18 | "start next" | Phase 3, registrations → PR #4 |
| 19 | "yes please" | Merged PR #4 |
| 20 | "yes start" | Phase 4, pagination + search → PR #5 |
| 21 | "merge and back to main and start" | Merged #5; Phase 5, JWT auth → PR #6 |
| 22 | "merge and back to main and start" | Merged #6; Phase 6A, frontend setup → PR #7 |
| 23 | "merge and back to main and start" | Merged #7; Phase 6B, events UI → PR #8 |
| 24 | "merge and back to main and start" | Merged #8; Phase 6C, registrations UI → PR #9 |
| 25 | "merge and back to main and start" | Merged #9; Phase 6D, auth UI → PR #10 |
| 26 | "merge and back to main and start" | Merged #10; Phase 7, this documentation, README, screenshots → PR #11 |

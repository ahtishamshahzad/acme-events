# AI Tools, Models and Configuration

## Tools and models

| Tool | Model | Used for |
|------|-------|----------|
| **Claude Code** (Anthropic's CLI coding agent), run in my terminal on this repository | **Claude Opus 5.5** (`claude-opus-5-5`) | Planning, writing code and tests, running commands (uv, pnpm, pytest, git, gh), reviewing, browser testing, documentation |

No other AI tools (ChatGPT, Copilot, etc.) were used for this assignment.

## Plugins / skills / integrations used inside Claude Code

| Name | What it did |
|------|-------------|
| `ai-core:project-orchestrator` skill | Turned the assignment brief + rubric into the phased plan in [`docs/project-management/`](../project-management/) (learning path, architecture, API spec, phases 0–8) |
| Playwright MCP server (browser automation) | Drove a real browser to test the web app and to execute the requests shown in the Swagger screenshots |
| `gh` (GitHub CLI) | Opened and merged the pull requests, **only when I asked** ("merge and back to main") |

## Configuration and settings

- **`.claude/settings.json`** (local only, not committed): `{"worktree": {"bgIsolation": "none"}}`. This makes Claude Code edit the main checkout directly instead of an isolated git worktree.
- **Permission mode:** auto mode. Claude Code asked before hard-to-reverse actions, e.g. the one force-push (to fix a commit author) was done only after my explicit approval.
- **Persistent instructions I gave** (stored in Claude Code's memory for this project):
  - work in the main checkout, not worktrees
  - commit with **my** name and email only, with no AI co-author trailer, so the history shows who is responsible for the code. This document is where AI use is disclosed instead.
  - workflow: Claude proposes and implements a phase on a feature branch and opens a PR; I review it, test it and say when to merge
- **Secrets:** Claude Code generated `JWT_SECRET_KEY` straight into the git-ignored `.env` and never printed it; only `.env.example` with placeholders is committed.

## How the work was split

The full, honest breakdown is in [what-i-wrote-myself.md](what-i-wrote-myself.md); every prompt is in [prompts.md](prompts.md).

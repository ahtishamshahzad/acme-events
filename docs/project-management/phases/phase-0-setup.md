# Phase 0 — Tools, Git, Monorepo Skeleton

**Goal:** one repo, pushed to a public GitHub repo, where `pnpm dev` runs nothing yet but Turborepo works.
**Branch:** create `main` first, then `chore/monorepo-setup`.
**Learn first:** L0 in [01-learning-path.md](../01-learning-path.md).

## Step 0.1 — Check your tools

Already on your machine: uv 0.13.9, Node 26, pnpm 9.15.5, PostgreSQL 14 (running via brew), git, gh (logged in).

```bash
uv --version && node --version && psql --version && gh auth status
cd /tmp && pnpm --version && cd -     # see the warning below
uv python install 3.13                # Python for the API, managed by uv
```

> ⚠️ **Stray `~/package.json`:** your home folder has a `package.json` (langchain deps, `packageManager: yarn`).
> Tools walk *up* the folders looking for config, so pnpm complains. Your project's own root `package.json`
> (Step 0.4) fixes this for the project. If odd errors keep coming, move that file away:
> `mv ~/package.json ~/package.json.bak`. Check first that nothing you use depends on it.

**Optional:** PostgreSQL 14 works. If you want newer, `brew services start postgresql@18`. Only run **one** on port 5432.

## Step 0.2 — Create the databases

```bash
psql postgres -c "\du"                                  # which role do you have? (often your mac username)
createdb acme_events
createdb acme_events_test
psql -l | grep acme                                     # both listed?
```
Note the user and password you will use in `DATABASE_URL`. Homebrew Postgres usually uses your mac username with no password:
`postgresql+asyncpg://apple@localhost:5432/acme_events`.

## Step 0.3 — Git + GitHub

```bash
cd ~/Desktop/PC/ice-assignment/assignment-3
git init -b main
```
Create `.gitignore` at the root. Think about each line:
```
# Python
__pycache__/
*.pyc
.venv/
.pytest_cache/
.ruff_cache/
# Node
node_modules/
dist/
.turbo/
# Env / secrets
.env
.env.*
!.env.example
# OS / editors
.DS_Store
.vscode/
.idea/
# Assignment source files (do not publish the brief)
*.pdf
```
First commit (docs + gitignore only):
```bash
git add .gitignore docs/
git commit -m "docs: add project plan and learning path"
gh repo create acme-events --public --source=. --remote=origin --push
```
✅ **Checkpoint:** the repo is visible on GitHub and `main` has 1 commit.

## Step 0.4 — Monorepo skeleton (on a branch)

```bash
git switch -c chore/monorepo-setup
mkdir -p apps/api apps/web
```

**`pnpm-workspace.yaml`**
```yaml
packages:
  - "apps/*"
```

**root `package.json`.** Pin the pnpm version you saw in Step 0.1:
```json
{
  "name": "acme-events",
  "private": true,
  "packageManager": "pnpm@9.15.5",
  "scripts": {
    "dev": "turbo run dev",
    "build": "turbo run build",
    "test": "turbo run test",
    "lint": "turbo run lint"
  },
  "devDependencies": {}
}
```
```bash
pnpm add -D -w turbo        # -w = install at the workspace root
```

**`turbo.json`.** Read every key and say out loud what it does:
```json
{
  "$schema": "https://turborepo.com/schema.json",
  "tasks": {
    "dev":   { "cache": false, "persistent": true },
    "build": { "dependsOn": ["^build"], "outputs": ["dist/**"] },
    "test":  { "outputs": [] },
    "lint":  { "outputs": [] }
  }
}
```

**`apps/api/package.json`.** This is the bridge that lets Turbo run uv:
```json
{
  "name": "api",
  "private": true,
  "scripts": {
    "dev": "uv run fastapi dev app/main.py --port 8000",
    "test": "uv run pytest",
    "lint": "uv run ruff check . && uv run ruff format --check .",
    "format": "uv run ruff format . && uv run ruff check --fix .",
    "requirements": "uv export --no-hashes --no-dev --format requirements-txt -o requirements.txt"
  }
}
```
(The Python project itself comes in Phase 1. The web app comes in Phase 6.)

✅ **Checkpoint:** `pnpm turbo run lint --dry-run` lists the `api` package without errors.

## Step 0.5 — Commit, PR, merge

```bash
git add -A
git commit -m "chore: set up turborepo + pnpm workspace skeleton"
git push -u origin chore/monorepo-setup
gh pr create --fill --base main
```
Ask Claude: *"Review PR chore/monorepo-setup against phase-0-setup.md"*. Then merge on GitHub and run:
```bash
git switch main && git pull
```

## Self-check questions
1. Why is `dev` marked `persistent` and `cache: false`?
2. Who installs Python packages, pnpm or uv? Why?
3. Why is `.env` ignored but `.env.example` committed?

## Git habit for the whole project
- `main` only changes through merged PRs. Never commit to `main` directly after this phase.
- Commit message style ([Conventional Commits](https://www.conventionalcommits.org)): `feat(events): add create endpoint`, `test(registrations): cover capacity limit`, `fix:`, `docs:`, `refactor:`, `chore:`.
- Small commits: **one logical change per commit**, usually 5–15 per feature branch.

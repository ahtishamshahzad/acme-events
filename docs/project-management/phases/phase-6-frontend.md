# Phase 6 — Frontend (Vite + React + TypeScript + HeroUI v3)

**Goal:** a small UI that shows every API feature for the demo video: list/search/paginate events, view an event and its registrations, register and cancel, log in, and create/edit/delete events.
**Rubric:** no direct marks, but it makes M12 (demo video, 10 marks) much stronger.
**Learn first:** L7.
**Branches (one PR each):** `feature/frontend-setup` → `feature/frontend-events` → `feature/frontend-registrations` → `feature/frontend-auth`

> HeroUI **v3** (current: 3.x) is a rewrite of v2: it needs **Tailwind v4**, has **no `HeroUIProvider`**, and many components
> use a compound API (e.g. `Card.Header`). Tutorials and AI answers often show **v2** code. Always check the component page on
> https://heroui.com/docs/react before you copy anything.

## 6A — `feature/frontend-setup`

```bash
cd apps
pnpm create vite@latest web --template react-ts
cd web
pnpm add @heroui/react @heroui/styles react-router @tanstack/react-query
pnpm add -D tailwindcss @tailwindcss/vite
```
(Or try `npx heroui-cli@latest init -t vite`, but the manual path teaches you more.)

1. `vite.config.ts`: add the `tailwindcss()` plugin and a dev proxy:
   ```ts
   server: { port: 5173, proxy: { "/api": { target: "http://127.0.0.1:8000", rewrite: (p) => p.replace(/^\/api/, "") } } }
   ```
   With the proxy, the browser only talks to `localhost:5173`, so there is no CORS problem in dev. Explain this in the video.
2. `src/index.css` (the order matters):
   ```css
   @import "tailwindcss";
   @import "@heroui/styles";
   ```
3. In `apps/web/package.json`, rename the package to `"web"`. The Vite template already has `dev`, `build` and `lint`.
4. Root: `pnpm install`, then `pnpm dev`, which should start **both** API (8000) and web (5173). 🎉 Turbo at work.
5. Put one HeroUI `Button` on the page to prove styling works.

Commit: `chore(web): scaffold vite react-ts app with heroui v3 and tailwind v4`, then `chore(web): proxy /api to fastapi in dev`.

## 6B — `feature/frontend-events`

**API layer first (`src/lib/api.ts`)**. One small `apiFetch<T>(path, options)` that:
- prefixes `/api`
- adds `Content-Type: application/json` and `Authorization: Bearer <token>` if logged in
- on `!res.ok`: parses `{detail}` (a string, or a 422 list) and throws an `ApiError(status, message)`
- on `204`: returns `undefined`

Write TypeScript types matching your Pydantic schemas (`Event`, `Registration`, `Page<T>`).
Stretch: generate them from `http://127.0.0.1:8000/openapi.json` with `openapi-typescript`.

**Pages** (React Router, `src/pages/`):
| Route | Page | HeroUI pieces (check v3 docs) |
|---|---|---|
| `/` | EventsPage: search box (title), date input, cards or table, pagination | Input, DateField/DatePicker, Card, Pagination, Spinner, Chip (seats left) |
| `/events/:id` | EventDetailPage: details + registrations list | Card, Table/List, Button |
| `/events/new`, `/events/:id/edit` | EventFormPage (protected, in 6D) | Form, TextField, NumberField, TextArea |

**Data:** a TanStack Query hook per call. `useEvents({skip, limit, title, date})` keys the query by all params.
Keep the filters in the **URL search params** so a search can be shared and survives a refresh.
Debounce the title input (~300 ms).

States to handle on every page: **loading**, **error** (show the API's `detail`), **empty**.

Commits: `feat(web): add typed api client`, `feat(web): events list with search, date filter and pagination`, `feat(web): event detail page`.

## 6C — `feature/frontend-registrations`
- A `RegistrationForm` on the detail page (name + email) uses `useMutation` → on success `invalidateQueries(["event", id])` and `["registrations", id]` so seats_left updates live.
- Show the API errors nicely: 409 "already registered" / "event is full", 422 field errors.
- A cancel button per registration, with a confirm dialog (HeroUI Modal/AlertDialog). This is a **UI** dialog, not `window.confirm`.
- Disable "Register" when `seats_left === 0`.

## 6D — `feature/frontend-auth`
- `src/lib/auth.tsx`: an `AuthContext` with `token`, `user`, `login`, `logout`, `signup`. Keep the token in `localStorage`. Note in the README: *fine for a demo; httpOnly cookies are safer in production*.
- Login must send **form data** (`URLSearchParams` with `username` and `password`) to `/api/auth/login`, because the API uses `OAuth2PasswordRequestForm`.
- `ProtectedRoute` wraps `/events/new` and `/events/:id/edit`. When logged out it redirects to `/login`.
- Show Create/Edit/Delete buttons only when logged in. On any 401 from the API: log out and redirect.
- A navbar showing the user email and a Logout button.

✅ **Final checkpoint (rehearse the demo):** logged out you can browse, search and register. Logging in lets you create, edit and delete. Filling an event to capacity shows "full". Registering twice shows the 409 message.

## Self-check
1. Where does the token live and how does it reach FastAPI?
2. What does the Vite proxy do, and why don't you see CORS errors?
3. What happens in the UI right after a successful registration, step by step (mutation → invalidate → refetch)?

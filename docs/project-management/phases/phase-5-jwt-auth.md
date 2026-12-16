# Phase 5 — JWT Authentication (Bonus B3)

**Goal:** users sign up and log in to get a JWT. Event POST/PUT/DELETE need it (401 otherwise). All GETs and registrations stay public. Swagger's **Authorize** button works.
**Branch:** `feature/jwt-auth` · **Rubric:** B3 (5), M6 (401)
**Learn first:** L5. Read the official FastAPI OAuth2 + JWT tutorial **fully** before coding.

```bash
cd apps/api && uv add pyjwt "pwdlib[argon2]" python-multipart   # multipart: OAuth2 form login (may already come with fastapi[standard])
openssl rand -hex 32    # paste into .env as JWT_SECRET_KEY. Never commit it.
```

## Step 5.1 — `User` model + schemas
Model per [02-architecture.md](../02-architecture.md#data-model). `email` is unique, indexed and lower-cased.
Schemas: `UserCreate` (password `min_length=8`), `UserRead` (**no password field**), `Token`.
Optional: add `Event.created_by` FK to record who created an event.

## Step 5.2 — `security.py` (crypto only, no DB queries)
- `password_hash = PasswordHash.recommended()` (Argon2)
- `hash_password(plain) -> str`, `verify_password(plain, hashed) -> bool`
- `create_access_token(subject: str) -> str`: payload `{"sub": str(user_id), "exp": now + ACCESS_TOKEN_EXPIRE_MINUTES}`, `jwt.encode(..., settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)`
- `decode_access_token(token) -> str`: `jwt.decode(..., algorithms=[settings.JWT_ALGORITHM])`. Catch `jwt.InvalidTokenError` (covers expired and tampered tokens) and raise your own `InvalidTokenError`.
  Always pass `algorithms=[...]` as a **list**; read why in the OWASP sheet.
- `oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")`
- `async def get_current_user(token = Depends(oauth2_scheme), db = Depends(get_db)) -> User`: decode, load the user via a service, then 401 if anything fails.
  Return 401 with the header `WWW-Authenticate: Bearer`.

## Step 5.3 — Services
- `register_user(db, data)`: email taken → `EmailAlreadyRegisteredError` (409). Store `hash_password(...)` only.
- `authenticate_user(db, email, password) -> User`: wrong email **or** wrong password → the same `InvalidCredentialsError` (401). Use the same message for both so attackers can't find which emails exist.

## Step 5.4 — Routes
- `POST /auth/register` (201, `UserRead`)
- `POST /auth/login` takes `form: Annotated[OAuth2PasswordRequestForm, Depends()]` and returns `Token`. The form field is called `username`; you treat it as the email. A **form** (not JSON) is what makes Swagger's Authorize button work.
- `GET /auth/me` → current user
- Protect events: add `current_user: Annotated[User, Depends(get_current_user)]` to POST/PUT/DELETE `/events`. GETs stay untouched.

✅ **Checkpoint (Swagger):** POST /events → 401 → register → click **Authorize** (email + password) → POST /events → 201 → GET /events works logged out.

## Step 5.5 — Tests (`tests/test_auth.py` + update `test_events.py`)
- Add an `auth_headers` fixture (register + login → `{"Authorization": f"Bearer {token}"}`) to `conftest.py`. Existing event tests now use it.
- Every *Authentication* scenario. For "expired" tokens, create one with a negative expiry. For "tampered", change one character.
- Check the stored password is hashed: query the DB in the test and compare.

Commits: `feat(auth): add User model and auth schemas` → `feat(auth): add password hashing and JWT helpers` →
`feat(auth): add register, login and me endpoints` → `feat(events): require auth for create, update, delete` → `test(auth): cover login, 401 and token errors`

## Self-check
1. Draw the login flow: form → verify hash → sign token → client stores it → `Authorization: Bearer` → `get_current_user`.
2. Is the JWT payload secret? (No. It is base64. Only the **signature** is protected.)
3. Why do login errors give the same message for "no such email" and "wrong password"?

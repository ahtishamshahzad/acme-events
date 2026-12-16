"""Password hashing and JWT access tokens (cryptography only, no database access).

* Passwords are hashed with **Argon2** (via ``pwdlib``): a slow, salted, memory-hard
  algorithm, so a leaked database does not reveal passwords. Hashing is one-way;
  login works by hashing the attempt and comparing.
* Access tokens are **JWTs** signed with HMAC-SHA256 using ``JWT_SECRET_KEY``. The
  payload (user id, expiry) is only base64-encoded — readable by anyone — but the
  signature proves the server issued it and that nobody changed it.
"""

from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from app.config import settings

# Argon2 with pwdlib's recommended parameters.
password_hash = PasswordHash.recommended()

# A real hash of a random password, checked when a login email does not exist, so
# "unknown email" takes as long as "wrong password" and response times cannot be used
# to discover which emails have accounts.
DUMMY_PASSWORD_HASH = password_hash.hash("dummy-password-for-timing-safety")


class InvalidTokenError(Exception):
    """Raised when a token is missing, malformed, tampered with or expired."""


def hash_password(plain_password: str) -> str:
    """Return the Argon2 hash of a password (includes a random salt)."""
    return password_hash.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Check a password attempt against a stored hash."""
    return password_hash.verify(plain_password, hashed_password)


def create_access_token(subject: str, expires_delta: timedelta | None = None) -> str:
    """Create a signed JWT for a user.

    Args:
        subject: Who the token is for — the user's id, as a string (``sub`` claim).
        expires_delta: Lifetime; defaults to ``ACCESS_TOKEN_EXPIRE_MINUTES``.

    Returns:
        The encoded token, sent by clients as ``Authorization: Bearer <token>``.
    """
    now = datetime.now(UTC)
    lifetime = expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": subject, "iat": now, "exp": now + lifetime}
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> str:
    """Verify a JWT and return its subject (the user id as a string).

    The signature and expiry are checked by PyJWT. ``algorithms`` is an explicit
    allow-list, so a forged token declaring ``"alg": "none"`` is rejected.

    Raises:
        InvalidTokenError: if the token is invalid in any way.
    """
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "sub"]},
        )
    except jwt.InvalidTokenError as exc:  # bad signature, expired, malformed...
        raise InvalidTokenError("Invalid or expired token") from exc
    return payload["sub"]

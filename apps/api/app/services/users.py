"""User accounts and authentication: sign-up, login, and resolving bearer tokens."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app import security
from app.models import User
from app.schemas import UserCreate
from app.services.exceptions import (
    AuthenticationError,
    EmailAlreadyRegisteredError,
    InvalidCredentialsError,
)


async def register_user(db: AsyncSession, data: UserCreate) -> User:
    """Create a user account, storing only a hash of the password.

    Raises:
        EmailAlreadyRegisteredError: if the email already has an account (409).
    """
    if await db.scalar(select(User.id).where(User.email == data.email)) is not None:
        raise EmailAlreadyRegisteredError(data.email)
    user = User(
        email=data.email,
        full_name=data.full_name,
        hashed_password=security.hash_password(data.password),
    )
    db.add(user)
    try:
        await db.commit()
    except IntegrityError as exc:  # two sign-ups with the same email at the same moment
        await db.rollback()
        raise EmailAlreadyRegisteredError(data.email) from exc
    await db.refresh(user)
    return user


async def authenticate_user(db: AsyncSession, email: str, password: str) -> User:
    """Return the user if the email and password match.

    Raises:
        InvalidCredentialsError: unknown email or wrong password (401).
    """
    user = await db.scalar(select(User).where(User.email == email.strip().lower()))
    if user is None:
        # Spend the same time as a real check so timing does not reveal valid emails.
        security.verify_password(password, security.DUMMY_PASSWORD_HASH)
        raise InvalidCredentialsError()
    if not security.verify_password(password, user.hashed_password):
        raise InvalidCredentialsError()
    return user


def issue_access_token(user: User) -> str:
    """Create a signed access token identifying this user."""
    return security.create_access_token(subject=str(user.id))


async def get_user_from_token(db: AsyncSession, token: str) -> User:
    """Resolve a bearer token to its user.

    Raises:
        AuthenticationError: invalid/expired token, or its user no longer exists (401).
    """
    try:
        user_id = int(security.decode_access_token(token))
    except (security.InvalidTokenError, ValueError) as exc:
        raise AuthenticationError("Could not validate credentials") from exc
    user = await db.get(User, user_id)
    if user is None:
        raise AuthenticationError("Could not validate credentials")
    return user

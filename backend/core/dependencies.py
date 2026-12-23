"""FastAPI authentication and role-based authorization dependencies."""

from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from backend.core.exceptions import AuthenticationError, PermissionDeniedError
from backend.core.security import decode_access_token
from database import get_db
from models import User

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/token",
    auto_error=False,
)


def get_token_payload(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> dict:
    """Extract and validate the JWT payload from Authorization Bearer header."""
    if not token:
        raise AuthenticationError("Authentication credentials were not provided.")
    return decode_access_token(token, db)


def get_current_user(
    payload: dict = Depends(get_token_payload),
    db: Session = Depends(get_db),
) -> User:
    """Resolve the active authenticated User from the JWT subject."""
    sub = payload.get("sub")
    if not sub:
        raise AuthenticationError("Invalid authentication token payload.")
    try:
        user_id = int(sub)
    except (TypeError, ValueError) as exc:
        raise AuthenticationError("Invalid user identifier in token.") from exc

    user = db.get(User, user_id)
    if user is None:
        raise AuthenticationError("User account no longer exists.")
    if not user.is_active:
        raise PermissionDeniedError("This user account is deactivated.")
    return user


def get_optional_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    """Return authenticated User if valid Bearer token is present, else None."""
    if not token:
        return None
    payload = decode_access_token(token, db)
    sub = payload.get("sub")
    if not sub:
        return None
    try:
        user_id = int(sub)
    except (TypeError, ValueError):
        return None
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        return None
    return user


def require_roles(*allowed_roles: str) -> Callable[..., User]:
    """Dependency factory enforcing that the authenticated user has one of `allowed_roles`."""

    def _role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise PermissionDeniedError(
                f"Access denied. Required role: {', '.join(allowed_roles)}."
            )
        return current_user

    return _role_checker

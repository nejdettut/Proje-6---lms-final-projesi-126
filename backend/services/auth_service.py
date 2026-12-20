"""Business logic for authentication and user account management."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.core.config import get_settings
from backend.core.exceptions import (
    AuthenticationError,
    ConflictError,
    LMSException,
    NotFoundError,
    PermissionDeniedError,
)
from backend.core.security import create_access_token, hash_password, verify_password
from backend.schemas.auth import LoginRequest, RegisterRequest, TokenResponse
from backend.schemas.user import AdminUserUpdateRequest, ProfileUpdateRequest, UserResponse
from models import User


def register_user(db: Session, data: RegisterRequest) -> User:
    """Register a new student account with an Argon2id hashed password."""
    normalized_email = data.email.strip().lower()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing is not None:
        raise ConflictError("An account with this email address already exists.")

    user = User(
        full_name=data.full_name.strip(),
        email=normalized_email,
        password_hash=hash_password(data.password),
        role="student",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> TokenResponse:
    """Validate credentials and issue a signed JWT access token."""
    normalized_email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == normalized_email))
    if user is None or not verify_password(password, user.password_hash):
        raise AuthenticationError("Invalid email or password.")
    if not user.is_active:
        raise PermissionDeniedError("This user account has been deactivated.")

    settings = get_settings()
    token = create_access_token(
        user_id=user.id,
        email=user.email,
        role=user.role,
    )
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in_minutes=settings.access_token_expire_minutes,
        user=UserResponse.model_validate(user),
    )


def login_user(db: Session, data: LoginRequest) -> TokenResponse:
    """Authenticate a user via JSON LoginRequest."""
    return authenticate_user(db, data.email, data.password)


def list_users(db: Session, role: str | None = None) -> list[User]:
    """Return all users, optionally filtered by role."""
    stmt = select(User).order_by(User.id.asc())
    if role:
        stmt = stmt.where(User.role == role)
    return list(db.scalars(stmt).all())


def update_own_profile(db: Session, user: User, data: ProfileUpdateRequest) -> User:
    """Update the authenticated user's profile name and/or password."""
    if data.full_name is not None:
        user.full_name = data.full_name.strip()

    if data.new_password is not None:
        if not data.current_password:
            raise LMSException(
                "Current password is required to set a new password.",
                status_code=400,
                error_code="CURRENT_PASSWORD_REQUIRED",
            )
        if not verify_password(data.current_password, user.password_hash):
            raise AuthenticationError("Current password is incorrect.")
        user.password_hash = hash_password(data.new_password)

    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def admin_update_user(
    db: Session,
    target_user_id: int,
    data: AdminUserUpdateRequest,
    acting_admin: User,
) -> User:
    """Allow an admin to update a user's role, active status, or name."""
    user = db.get(User, target_user_id)
    if user is None:
        raise NotFoundError("User not found.")

    if user.id == acting_admin.id and data.is_active is False:
        raise LMSException(
            "Administrators cannot deactivate their own account.",
            status_code=400,
            error_code="SELF_DEACTIVATION_FORBIDDEN",
        )

    if data.role is not None:
        user.role = data.role
    if data.is_active is not None:
        user.is_active = data.is_active
    if data.full_name is not None:
        user.full_name = data.full_name.strip()

    db.add(user)
    db.commit()
    db.refresh(user)
    return user

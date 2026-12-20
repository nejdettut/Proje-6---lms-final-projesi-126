"""User profile and admin user management routes (/api/v1/users)."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.core.dependencies import get_current_user, require_roles
from backend.schemas.user import (
    AdminUserUpdateRequest,
    ProfileUpdateRequest,
    UserResponse,
)
from backend.services import auth_service
from database import get_db
from models import User

router = APIRouter(prefix="/users", tags=["Users"])


@router.get(
    "",
    response_model=list[UserResponse],
    summary="List all users (Admin only)",
)
def list_users(
    role: Optional[str] = Query(default=None, pattern="^(admin|instructor|student)$"),
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin")),
) -> list[UserResponse]:
    users = auth_service.list_users(db, role=role)
    return [UserResponse.model_validate(u) for u in users]


@router.patch(
    "/me",
    response_model=UserResponse,
    summary="Update own profile",
)
def update_my_profile(
    payload: ProfileUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserResponse:
    user = auth_service.update_own_profile(db, current_user, payload)
    return UserResponse.model_validate(user)


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
    summary="Update user role or active status (Admin only)",
)
def admin_update_user(
    user_id: int,
    payload: AdminUserUpdateRequest,
    db: Session = Depends(get_db),
    acting_admin: User = Depends(require_roles("admin")),
) -> UserResponse:
    user = auth_service.admin_update_user(db, user_id, payload, acting_admin)
    return UserResponse.model_validate(user)

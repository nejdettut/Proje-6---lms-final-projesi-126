"""Authentication API routes (/api/v1/auth)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from backend.core.dependencies import get_current_user, get_token_payload
from backend.core.security import login_rate_limiter, revoke_token
from backend.schemas.auth import (
    LoginRequest,
    LogoutResponse,
    RegisterRequest,
    TokenResponse,
)
from backend.schemas.user import UserResponse
from backend.services import auth_service
from database import get_db
from models import User

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _client_key(request: Request, identifier: str) -> str:
    host = request.client.host if request.client else "unknown"
    return f"{host}:{identifier.strip().lower()}"


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new student account",
)
def register(
    payload: RegisterRequest,
    db: Session = Depends(get_db),
) -> UserResponse:
    user = auth_service.register_user(db, payload)
    return UserResponse.model_validate(user)


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Log in with email and password (JSON)",
)
def login(
    payload: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> TokenResponse:
    login_rate_limiter.check(_client_key(request, payload.email))
    return auth_service.login_user(db, payload)


@router.post(
    "/token",
    response_model=TokenResponse,
    summary="OAuth2 Password Flow token endpoint (for Swagger UI)",
)
def login_oauth2_form(
    request: Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
) -> TokenResponse:
    login_rate_limiter.check(_client_key(request, form_data.username))
    return auth_service.authenticate_user(db, form_data.username, form_data.password)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get the currently authenticated user",
)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.post(
    "/logout",
    response_model=LogoutResponse,
    summary="Revoke the active JWT token and end session",
)
def logout(
    token_payload: dict = Depends(get_token_payload),
    db: Session = Depends(get_db),
) -> LogoutResponse:
    revoke_token(token_payload, db)
    return LogoutResponse(message="Successfully logged out.")

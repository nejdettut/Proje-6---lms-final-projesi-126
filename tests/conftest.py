"""Shared pytest fixtures, isolated SQLite DB, auth helpers, and AI mocks."""

from __future__ import annotations

import json
import sys
from collections.abc import Callable, Generator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import backend.main as backend_main  # noqa: E402
import database as root_database  # noqa: E402
import models  # noqa: E402, F401
from ai.providers.base_provider import AIProviderResponse, BaseAIProvider  # noqa: E402
from ai_service import AIService, get_ai_service  # noqa: E402
from backend.core.config import Settings  # noqa: E402
from backend.core.exceptions import AIServiceError  # noqa: E402
from backend.core.security import (  # noqa: E402
    ai_rate_limiter,
    clear_revoked_tokens,
    hash_password,
    login_rate_limiter,
)
from database import Base, get_db  # noqa: E402
from models import User  # noqa: E402


class MockAIProvider(BaseAIProvider):
    """Configurable mock AI provider for deterministic testing."""

    def __init__(
        self,
        *,
        provider_name: str = "gemini",
        model_name: str = "mock-gemini-2.5-flash",
        configured: bool = True,
        response_text: str | None = None,
        error: AIServiceError | None = None,
        raise_timeout: bool = False,
        raise_provider_error: bool = False,
        return_invalid_json: bool = False,
        input_tokens: int = 100,
        output_tokens: int = 50,
    ) -> None:
        self.provider_name = provider_name
        self.model_name = model_name
        self.configured = configured
        self.response_text = response_text
        self.error = error
        self.raise_timeout = raise_timeout
        self.raise_provider_error = raise_provider_error
        self.return_invalid_json = return_invalid_json
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.calls: list[dict[str, Any]] = []

    def is_configured(self) -> bool:
        return self.configured

    def generate(
        self,
        prompt: str,
        *,
        system_instruction: str | None = None,
        expect_json: bool = False,
    ) -> AIProviderResponse:
        self.calls.append(
            {
                "prompt": prompt,
                "system_instruction": system_instruction,
                "expect_json": expect_json,
            }
        )
        if self.error is not None:
            raise self.error
        if self.raise_timeout:
            raise AIServiceError(
                f"{self.provider_name} request timed out. Please try again.",
                status_code=504,
                error_code="AI_TIMEOUT",
            )
        if self.raise_provider_error:
            raise AIServiceError(
                f"{self.provider_name} provider encountered an error.",
                status_code=502,
                error_code="AI_PROVIDER_ERROR",
            )
        if self.return_invalid_json:
            return AIProviderResponse(
                text="not-valid-json {{{",
                provider=self.provider_name,
                model_name=self.model_name,
                input_tokens=self.input_tokens,
                output_tokens=self.output_tokens,
            )

        text = self.response_text
        if text is None:
            text = (
                json.dumps({"message": "ok"})
                if expect_json
                else "Mock AI tutor explanation."
            )
        return AIProviderResponse(
            text=text,
            provider=self.provider_name,
            model_name=self.model_name,
            input_tokens=self.input_tokens,
            output_tokens=self.output_tokens,
        )


@pytest.fixture(autouse=True)
def _reset_security_state(monkeypatch: pytest.MonkeyPatch) -> Generator[None, None, None]:
    """Reset in-memory rate limiters and revoked JWT store before each test."""
    login_rate_limiter.reset()
    ai_rate_limiter.reset()
    clear_revoked_tokens()
    # Prevent app lifespan from ever touching the on-disk lms.db
    monkeypatch.setattr(backend_main, "init_db", lambda: None)
    monkeypatch.setattr(root_database, "init_db", lambda: None)
    yield
    login_rate_limiter.reset()
    ai_rate_limiter.reset()
    clear_revoked_tokens()
    backend_main.app.dependency_overrides.clear()


@pytest.fixture()
def db_engine():
    """Create a fresh isolated in-memory SQLite engine per test function."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record) -> None:  # type: ignore[no-untyped-def]
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def session_factory(db_engine) -> sessionmaker[Session]:
    """Return a SQLAlchemy sessionmaker bound to the isolated test engine."""
    return sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=db_engine,
        class_=Session,
    )


@pytest.fixture()
def db_session(session_factory: sessionmaker[Session]) -> Generator[Session, None, None]:
    """Yield a scoped SQLAlchemy session for direct DB setup and assertions."""
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def ai_provider_state() -> dict[str, Any]:
    """Mutable container holding the active mock AI providers for a test."""
    return {
        "primary_name": "gemini",
        "providers": {
            "gemini": MockAIProvider(provider_name="gemini", configured=True),
            "groq": MockAIProvider(
                provider_name="groq",
                model_name="mock-groq-llama",
                configured=False,
            ),
        },
    }


@pytest.fixture()
def set_ai_providers(
    ai_provider_state: dict[str, Any],
) -> Callable[..., dict[str, BaseAIProvider]]:
    """Configure primary/backup MockAIProvider instances used by get_ai_service."""

    def _configure(
        *,
        gemini: BaseAIProvider | None = None,
        groq: BaseAIProvider | None = None,
        primary_name: str = "gemini",
        providers: dict[str, BaseAIProvider] | None = None,
    ) -> dict[str, BaseAIProvider]:
        if providers is not None:
            ai_provider_state["providers"] = providers
        else:
            new_providers: dict[str, BaseAIProvider] = {}
            if gemini is not None:
                new_providers["gemini"] = gemini
            if groq is not None:
                new_providers["groq"] = groq
            if new_providers:
                ai_provider_state["providers"] = new_providers
        ai_provider_state["primary_name"] = primary_name
        return ai_provider_state["providers"]

    return _configure


@pytest.fixture()
def client(
    session_factory: sessionmaker[Session],
    ai_provider_state: dict[str, Any],
) -> Generator[TestClient, None, None]:
    """FastAPI TestClient wired to the isolated test DB and mock AI service."""

    def _override_get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    def _override_get_ai_service() -> AIService:
        test_settings = Settings(
            ai_provider=ai_provider_state["primary_name"],
            gemini_api_key="",
            groq_api_key="",
        )
        return AIService(
            settings=test_settings,
            providers=ai_provider_state["providers"],
        )

    backend_main.app.dependency_overrides[get_db] = _override_get_db
    backend_main.app.dependency_overrides[get_ai_service] = _override_get_ai_service

    test_client = TestClient(backend_main.app)
    try:
        yield test_client
    finally:
        backend_main.app.dependency_overrides.clear()


def create_user(
    db_session: Session,
    *,
    full_name: str,
    email: str,
    password: str = "StrongPass123!",
    role: str = "student",
    is_active: bool = True,
) -> User:
    """Insert a user directly into the test database with an Argon2id password hash."""
    user = User(
        full_name=full_name,
        email=email.strip().lower(),
        password_hash=hash_password(password),
        role=role,
        is_active=is_active,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def login_and_get_headers(
    client: TestClient,
    *,
    email: str,
    password: str = "StrongPass123!",
) -> dict[str, str]:
    """Log in via /api/v1/auth/login and return Authorization Bearer headers."""
    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200, f"Login failed for {email}: {response.text}"
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def create_and_login_user(
    client: TestClient,
    db_session: Session,
    *,
    full_name: str,
    email: str,
    password: str = "StrongPass123!",
    role: str = "student",
) -> tuple[User, dict[str, str]]:
    """Create a user in DB, log them in, and return (User, auth_headers)."""
    user = create_user(
        db_session,
        full_name=full_name,
        email=email,
        password=password,
        role=role,
    )
    headers = login_and_get_headers(client, email=email, password=password)
    return user, headers


@pytest.fixture()
def admin_auth(
    client: TestClient, db_session: Session
) -> tuple[User, dict[str, str]]:
    return create_and_login_user(
        client,
        db_session,
        full_name="Admin User",
        email="admin@lms.com",
        role="admin",
    )


@pytest.fixture()
def admin_user(admin_auth: tuple[User, dict[str, str]]) -> User:
    return admin_auth[0]


@pytest.fixture()
def admin_headers(admin_auth: tuple[User, dict[str, str]]) -> dict[str, str]:
    return admin_auth[1]


@pytest.fixture()
def instructor_auth(
    client: TestClient, db_session: Session
) -> tuple[User, dict[str, str]]:
    return create_and_login_user(
        client,
        db_session,
        full_name="Primary Instructor",
        email="instructor@lms.com",
        role="instructor",
    )


@pytest.fixture()
def instructor_user(instructor_auth: tuple[User, dict[str, str]]) -> User:
    return instructor_auth[0]


@pytest.fixture()
def instructor_headers(instructor_auth: tuple[User, dict[str, str]]) -> dict[str, str]:
    return instructor_auth[1]


@pytest.fixture()
def other_instructor_auth(
    client: TestClient, db_session: Session
) -> tuple[User, dict[str, str]]:
    return create_and_login_user(
        client,
        db_session,
        full_name="Other Instructor",
        email="other.instructor@lms.com",
        role="instructor",
    )


@pytest.fixture()
def other_instructor_user(other_instructor_auth: tuple[User, dict[str, str]]) -> User:
    return other_instructor_auth[0]


@pytest.fixture()
def other_instructor_headers(
    other_instructor_auth: tuple[User, dict[str, str]]
) -> dict[str, str]:
    return other_instructor_auth[1]


@pytest.fixture()
def student_auth(
    client: TestClient, db_session: Session
) -> tuple[User, dict[str, str]]:
    return create_and_login_user(
        client,
        db_session,
        full_name="Student One",
        email="student@lms.com",
        role="student",
    )


@pytest.fixture()
def student_user(student_auth: tuple[User, dict[str, str]]) -> User:
    return student_auth[0]


@pytest.fixture()
def student_headers(student_auth: tuple[User, dict[str, str]]) -> dict[str, str]:
    return student_auth[1]


@pytest.fixture()
def other_student_auth(
    client: TestClient, db_session: Session
) -> tuple[User, dict[str, str]]:
    return create_and_login_user(
        client,
        db_session,
        full_name="Student Two",
        email="other.student@lms.com",
        role="student",
    )


@pytest.fixture()
def other_student_user(other_student_auth: tuple[User, dict[str, str]]) -> User:
    return other_student_auth[0]


@pytest.fixture()
def other_student_headers(
    other_student_auth: tuple[User, dict[str, str]]
) -> dict[str, str]:
    return other_student_auth[1]

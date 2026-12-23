"""Central application configuration loaded from environment variables."""

from __future__ import annotations

import hashlib
import os
import secrets
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    """Application settings validated with Pydantic."""

    app_env: str = Field(default="development", alias="APP_ENV")
    app_name: str = Field(default="AI-Powered LMS", alias="APP_NAME")
    app_version: str = Field(default="1.0.0", alias="APP_VERSION")

    database_url: str = Field(
        default=f"sqlite:///{(PROJECT_ROOT / 'lms.db').as_posix()}",
        alias="DATABASE_URL",
    )

    # Set by the Vercel / Neon integration; used when DATABASE_URL is not set
    postgres_url: str = Field(default="", alias="POSTGRES_URL")

    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")

    jwt_secret_key: str = Field(
        default="dev-local-secret-key-change-in-production-9f8e7d6c5b4a3210",
        alias="JWT_SECRET_KEY",
    )
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(
        default=30, alias="ACCESS_TOKEN_EXPIRE_MINUTES"
    )

    ai_provider: str = Field(default="gemini", alias="AI_PROVIDER")
    ai_model: str = Field(default="gemini-4-hydrogen", alias="AI_MODEL")
    groq_model: str = Field(default="openai/gpt-oss-120b", alias="GROQ_MODEL")
    ai_timeout_seconds: int = Field(default=30, alias="AI_TIMEOUT_SECONDS")

    backend_url: str = Field(default="http://localhost:8000", alias="BACKEND_URL")
    cors_origins: str = Field(
        default="http://localhost:8501,http://127.0.0.1:8501",
        alias="CORS_ORIGINS",
    )

    login_rate_limit_max_attempts: int = Field(
        default=10, alias="LOGIN_RATE_LIMIT_MAX_ATTEMPTS"
    )
    login_rate_limit_window_seconds: int = Field(
        default=60, alias="LOGIN_RATE_LIMIT_WINDOW_SECONDS"
    )
    ai_rate_limit_max_requests: int = Field(
        default=30, alias="AI_RATE_LIMIT_MAX_REQUESTS"
    )
    ai_rate_limit_window_seconds: int = Field(
        default=60, alias="AI_RATE_LIMIT_WINDOW_SECONDS"
    )

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    @property
    def cors_origin_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a clean list."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def resolved_database_url(self) -> str:
        """Resolve relative SQLite paths cleanly against PROJECT_ROOT."""
        url = self.database_url.strip()
        explicit = "database_url" in self.model_fields_set and bool(url)
        if not explicit and self.postgres_url.strip():
            url = self.postgres_url.strip()
        for prefix in ("postgres://", "postgresql://"):
            if url.startswith(prefix):
                return "postgresql+psycopg://" + url[len(prefix):]
        if not url or (os.getenv("VERCEL") and url.startswith("sqlite")):
            # Vercel's filesystem is read-only except /tmp (data is not persistent)
            if os.getenv("VERCEL"):
                return "sqlite:////tmp/lms.db"
            return f"sqlite:///{(PROJECT_ROOT / 'lms.db').as_posix()}"
        if url.startswith("sqlite:///./"):
            rel = url.replace("sqlite:///./", "", 1)
            return f"sqlite:///{(PROJECT_ROOT / rel).as_posix()}"
        return url


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    settings = Settings()
    if os.getenv("VERCEL"):
        _harden_jwt_secret(settings)
    return settings


def _harden_jwt_secret(settings: Settings) -> None:
    """Never sign tokens on a public deployment with a key published in the repo."""
    key = settings.jwt_secret_key.strip()
    if key and not key.startswith(("dev-local-secret", "replace_with")):
        return
    db_url = settings.resolved_database_url
    if db_url.startswith("postgresql"):
        # Secret and identical across function instances
        settings.jwt_secret_key = hashlib.sha256(f"jwt:{db_url}".encode()).hexdigest()
    else:
        settings.jwt_secret_key = secrets.token_hex(32)

"""FastAPI application entrypoint for AI-Powered LMS."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from fastapi import APIRouter, Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from backend.api import (
    ai,
    analytics,
    auth,
    courses,
    enrollments,
    lessons,
    progress,
    quizzes,
    users,
)
from backend.core.config import get_settings
from backend.core.exceptions import register_exception_handlers
from database import check_db_connection, get_db, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):  # type: ignore[no-untyped-def]
    """Ensure database tables exist on startup."""
    init_db()
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Modular, role-based, AI-Powered Learning Management System API "
            "supporting Gemini and Groq providers."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    @app.get("/health", tags=["Health"], summary="Root health check")
    def root_health(db: Session = Depends(get_db)) -> dict[str, Any]:
        db_ok = check_db_connection(db)
        return {
            "status": "ok" if db_ok else "degraded",
            "database": "connected" if db_ok else "disconnected",
            "version": settings.app_version,
            "environment": settings.app_env,
        }

    api_v1 = APIRouter(prefix="/api/v1")

    @api_v1.get("/health", tags=["Health"], summary="API v1 health check")
    def api_v1_health(db: Session = Depends(get_db)) -> dict[str, Any]:
        db_ok = check_db_connection(db)
        return {
            "status": "ok" if db_ok else "degraded",
            "database": "connected" if db_ok else "disconnected",
            "version": settings.app_version,
            "environment": settings.app_env,
            "ai_provider": settings.ai_provider,
        }

    api_v1.include_router(auth.router)
    api_v1.include_router(users.router)
    api_v1.include_router(courses.router)
    api_v1.include_router(lessons.router)
    api_v1.include_router(enrollments.router)
    api_v1.include_router(progress.router)
    api_v1.include_router(quizzes.router)
    api_v1.include_router(ai.router)
    api_v1.include_router(analytics.router)

    app.include_router(api_v1)
    return app


app = create_app()

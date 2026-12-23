"""SQLAlchemy database engine, session factory, and initialization helpers.

Preserved at project root as required by LMS_AI_MASTER_PLAN.md.
Designed for SQLite by default with clean portability to PostgreSQL.
"""

from __future__ import annotations

import os
from collections.abc import Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker
from sqlalchemy.pool import NullPool

from backend.core.config import get_settings


class Base(DeclarativeBase):
    """Base declarative class for all SQLAlchemy ORM models."""


settings = get_settings()
DATABASE_URL = settings.resolved_database_url

_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

_engine_kwargs: dict = {}
if DATABASE_URL.startswith("postgresql+psycopg"):
    # Server-side prepared statements break behind transaction poolers (Neon)
    _connect_args = {"prepare_threshold": None}
    if os.getenv("VERCEL"):
        _engine_kwargs["poolclass"] = NullPool

engine = create_engine(
    DATABASE_URL,
    connect_args=_connect_args,
    pool_pre_ping=True,
    future=True,
    **_engine_kwargs,
)


if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record) -> None:  # type: ignore[no-untyped-def]
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    class_=Session,
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped SQLAlchemy session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Import all ORM models and create missing database tables."""
    import models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def check_db_connection(db: Session | None = None) -> bool:
    """Verify database connectivity with a lightweight query."""
    try:
        if db is not None:
            db.execute(text("SELECT 1"))
            return True
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False

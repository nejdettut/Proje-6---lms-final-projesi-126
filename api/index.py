"""Vercel Python function: serves the existing FastAPI app under /api/*."""

from __future__ import annotations

import os
import sys
import threading
from contextlib import contextmanager
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import Request  # noqa: E402
from fastapi.concurrency import run_in_threadpool  # noqa: E402
from sqlalchemy import select, text  # noqa: E402

from backend.main import app  # noqa: E402
from database import SessionLocal, engine, init_db  # noqa: E402
from models import User  # noqa: E402
from ai.request_context import current_oidc_token  # noqa: E402

_ready = False
_lock = threading.Lock()


@contextmanager
def _db_lock():
    """Stop two cold-starting instances from creating/seeding at the same time."""
    if engine.dialect.name != "postgresql":
        yield
        return
    # Transaction-scoped lock: also safe behind Neon's transaction pooler
    with engine.begin() as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(726001)"))
        yield


def _demo_enabled() -> bool:
    return os.getenv("SEED_DEMO_DATA", "true").strip().lower() not in ("0", "false", "no")


def bootstrap() -> None:
    """Create missing tables and seed demo data into an empty database, once."""
    global _ready
    with _lock:
        if _ready:
            return
        with _db_lock():
            init_db()
            with SessionLocal() as db:
                empty = db.scalar(select(User.id).limit(1)) is None
            if empty and _demo_enabled():
                from scripts.seed_data import seed

                seed()
        _ready = True


@app.middleware("http")
async def _ensure_database(request: Request, call_next):
    if not _ready:
        await run_in_threadpool(bootstrap)
    # Vercel OIDC token'ını AI sağlayıcısına aktar (Vercel AI Gateway, anahtarsız).
    reset = current_oidc_token.set(request.headers.get("x-vercel-oidc-token"))
    try:
        return await call_next(request)
    finally:
        current_oidc_token.reset(reset)


@app.get("/api/v1/demo-accounts", tags=["Health"])
def demo_accounts() -> list[dict[str, str]]:
    """Publicly documented demo logins shown on the sign-in screen."""
    if not _demo_enabled():
        return []
    accounts = [
        {"role": "Eğitmen", "email": "instructor@lms.com", "password": "Instructor123!"},
        {"role": "Öğrenci", "email": "student@lms.com", "password": "Student123!"},
    ]
    if not os.getenv("SEED_ADMIN_PASSWORD") and not os.getenv("VERCEL"):
        accounts.insert(0, {"role": "Yönetici", "email": "admin@lms.com", "password": "Admin123!"})
    return accounts

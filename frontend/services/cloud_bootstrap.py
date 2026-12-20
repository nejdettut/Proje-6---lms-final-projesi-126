"""Streamlit Cloud bootstrap helper.

Synchronizes Streamlit Secrets into environment variables and, when running in a
single-container environment (such as Streamlit Community Cloud without an external
BACKEND_URL), starts the FastAPI backend in a background thread so Streamlit still
communicates strictly via HTTP REST calls.
"""

from __future__ import annotations

import os
import threading
import time
from urllib.parse import urlparse

import httpx
import streamlit as st

_SECRET_KEYS = (
    "APP_ENV",
    "DATABASE_URL",
    "GEMINI_API_KEY",
    "GROQ_API_KEY",
    "JWT_SECRET_KEY",
    "JWT_ALGORITHM",
    "ACCESS_TOKEN_EXPIRE_MINUTES",
    "AI_PROVIDER",
    "AI_MODEL",
    "GROQ_MODEL",
    "AI_TIMEOUT_SECONDS",
    "BACKEND_URL",
    "CORS_ORIGINS",
)


def sync_streamlit_secrets() -> None:
    """Propagate keys from st.secrets to os.environ when present."""
    try:
        secrets = st.secrets
    except Exception:
        return

    updated = False
    for key in _SECRET_KEYS:
        if key in secrets:
            val = str(secrets[key]).strip().strip('"').strip("'")
            if val and os.environ.get(key) != val:
                os.environ[key] = val
                updated = True

    if updated:
        try:
            from backend.core.config import get_settings

            get_settings.cache_clear()
        except Exception:
            pass


def _is_local_backend(url: str) -> bool:
    parsed = urlparse(url)
    return parsed.hostname in ("localhost", "127.0.0.1", "0.0.0.0")


def _backend_healthy(url: str) -> bool:
    try:
        resp = httpx.get(f"{url.rstrip('/')}/api/v1/health", timeout=1.5)
        return resp.status_code == 200
    except Exception:
        return False


@st.cache_resource(show_spinner="Backend servisi başlatılıyor...")
def ensure_backend_running() -> str:
    """Ensure the FastAPI backend is reachable; start embedded uvicorn if needed."""
    sync_streamlit_secrets()
    backend_url = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")

    if _backend_healthy(backend_url):
        return backend_url

    if not _is_local_backend(backend_url):
        # External backend configured; do not start a local server
        return backend_url

    parsed = urlparse(backend_url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 8000

    # Seed demo accounts/courses idempotently for first-run cloud deployments
    try:
        from scripts.seed_data import seed

        seed()
    except Exception:
        pass

    import uvicorn

    from backend.main import app as fastapi_app

    config = uvicorn.Config(
        fastapi_app,
        host=host,
        port=port,
        log_level="warning",
    )
    server = uvicorn.Server(config)

    thread = threading.Thread(target=server.run, daemon=True, name="embedded-fastapi")
    thread.start()

    # Wait briefly until FastAPI is accepting HTTP requests
    deadline = time.monotonic() + 15.0
    while time.monotonic() < deadline:
        if _backend_healthy(backend_url):
            break
        time.sleep(0.25)

    return backend_url

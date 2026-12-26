"""Per-request context shared with AI providers (set by the Vercel middleware)."""

from __future__ import annotations

from contextvars import ContextVar

# Vercel'in her fonksiyon çağrısına eklediği OIDC token (x-vercel-oidc-token).
# Değeri asla loglanmaz.
current_oidc_token: ContextVar[str | None] = ContextVar("current_oidc_token", default=None)

"""Security primitives: Argon2id password hashing, JWT tokens, and rate limiting."""

from __future__ import annotations

import threading
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from pwdlib import PasswordHash
from sqlalchemy import delete
from sqlalchemy.orm import Session

from backend.core.config import get_settings
from backend.core.exceptions import AuthenticationError, RateLimitError
from models import RevokedToken

password_hasher = PasswordHash.recommended()

# In-memory revoked token store (JTI -> expiry timestamp) for immediate logout support
_revoked_jtis: dict[str, float] = {}
_revoked_lock = threading.Lock()


def hash_password(plain_password: str) -> str:
    """Hash a plain-text password using Argon2id."""
    return password_hasher.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against an Argon2id hash."""
    try:
        return password_hasher.verify(plain_password, hashed_password)
    except Exception:
        return False


def create_access_token(
    *,
    user_id: int,
    email: str,
    role: str,
    expires_delta: timedelta | None = None,
) -> str:
    """Create a signed JWT access token."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.access_token_expire_minutes)
    )
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "email": email,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str, db: Session | None = None) -> dict[str, Any]:
    """Decode and validate a JWT access token, checking revocation."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("Access token has expired. Please log in again.") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthenticationError("Invalid authentication token.") from exc

    jti = payload.get("jti")
    if jti and is_token_revoked(str(jti), db):
        raise AuthenticationError("Token has been revoked. Please log in again.")

    return payload


def revoke_token(payload: dict[str, Any], db: Session | None = None) -> None:
    """Record a token's JTI as revoked until its expiration time."""
    jti = payload.get("jti")
    exp = float(payload.get("exp", time.time() + 3600))
    if not jti:
        return
    now = time.time()
    with _revoked_lock:
        # Opportunistically prune expired entries
        expired = [k for k, v in _revoked_jtis.items() if v <= now]
        for key in expired:
            del _revoked_jtis[key]
        _revoked_jtis[str(jti)] = exp
    if db is not None:
        db.execute(delete(RevokedToken).where(RevokedToken.expires_at <= now))
        db.merge(RevokedToken(jti=str(jti), expires_at=exp))
        db.commit()


def is_token_revoked(jti: str, db: Session | None = None) -> bool:
    """Check whether a token JTI has been revoked."""
    with _revoked_lock:
        exp = _revoked_jtis.get(jti)
        if exp is None:
            if db is None:
                return False
            record = db.get(RevokedToken, jti)
            return record is not None and record.expires_at > time.time()
        if exp <= time.time():
            del _revoked_jtis[jti]
            return False
        return True


def clear_revoked_tokens() -> None:
    """Clear revoked tokens (used in tests)."""
    with _revoked_lock:
        _revoked_jtis.clear()


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter."""

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._buckets: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        """Record a hit for `key` and raise RateLimitError if limit exceeded."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        with self._lock:
            bucket = self._buckets[key]
            while bucket and bucket[0] < cutoff:
                bucket.popleft()
            if len(bucket) >= self.max_requests:
                raise RateLimitError(
                    "Too many requests. Please wait before trying again."
                )
            bucket.append(now)

    def reset(self) -> None:
        """Reset all rate-limit counters (used in tests)."""
        with self._lock:
            self._buckets.clear()


_settings = get_settings()
login_rate_limiter = SlidingWindowRateLimiter(
    max_requests=_settings.login_rate_limit_max_attempts,
    window_seconds=_settings.login_rate_limit_window_seconds,
)
ai_rate_limiter = SlidingWindowRateLimiter(
    max_requests=_settings.ai_rate_limit_max_requests,
    window_seconds=_settings.ai_rate_limit_window_seconds,
)

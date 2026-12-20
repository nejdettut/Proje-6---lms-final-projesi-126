"""AI usage metadata persistence (excludes sensitive student text by default)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from models import AIUsageLog


def record_ai_usage(
    db: Session,
    *,
    user_id: int,
    feature: str,
    provider: str,
    model_name: str,
    input_tokens: int = 0,
    output_tokens: int = 0,
    status: str = "success",
) -> AIUsageLog:
    """Persist an AIUsageLog metadata record."""
    log = AIUsageLog(
        user_id=user_id,
        feature=feature,
        provider=provider,
        model_name=model_name,
        input_tokens=max(0, int(input_tokens)),
        output_tokens=max(0, int(output_tokens)),
        status=status,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def list_ai_usage(
    db: Session,
    *,
    user_id: int | None = None,
    limit: int = 100,
) -> list[AIUsageLog]:
    """Return recent AI usage logs (scoped to user_id when provided)."""
    stmt = select(AIUsageLog).order_by(AIUsageLog.created_at.desc()).limit(limit)
    if user_id is not None:
        stmt = stmt.where(AIUsageLog.user_id == user_id)
    return list(db.scalars(stmt).all())

"""Analytics API routes (/api/v1/analytics)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.core.dependencies import require_roles
from backend.services import analytics_service
from database import get_db
from models import User

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get(
    "/system",
    summary="Get platform-wide analytics (Admin only)",
)
def system_analytics(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles("admin")),
) -> dict[str, Any]:
    return analytics_service.get_system_analytics(db)


@router.get(
    "/instructor",
    summary="Get instructor-scoped analytics (Instructor or Admin)",
)
def instructor_analytics(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("instructor", "admin")),
) -> dict[str, Any]:
    return analytics_service.get_instructor_analytics(db, current_user)

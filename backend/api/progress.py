"""Learning progress API routes (/api/v1/progress)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.core.dependencies import get_current_user
from backend.schemas.enrollment import (
    CourseProgressResponse,
    LessonProgressResponse,
    MyProgressSummaryResponse,
)
from backend.services import progress_service
from database import get_db
from models import User

router = APIRouter(prefix="/progress", tags=["Progress"])


@router.post(
    "/lessons/{lesson_id}/complete",
    response_model=LessonProgressResponse,
    summary="Mark a lesson as completed for the current user",
)
def complete_lesson(
    lesson_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LessonProgressResponse:
    record = progress_service.mark_lesson_complete(db, lesson_id, current_user)
    return LessonProgressResponse.model_validate(record)


@router.get(
    "/courses/{course_id}",
    response_model=CourseProgressResponse,
    summary="Get current user's progress for a specific course",
)
def course_progress(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> CourseProgressResponse:
    return progress_service.calculate_course_progress(db, current_user.id, course_id)


@router.get(
    "/me",
    response_model=MyProgressSummaryResponse,
    summary="Get overall learning progress summary for the current user",
)
def my_progress(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> MyProgressSummaryResponse:
    return progress_service.get_my_progress_summary(db, current_user)

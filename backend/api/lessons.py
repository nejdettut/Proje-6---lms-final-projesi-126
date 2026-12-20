"""Lesson management API routes (/api/v1/courses/{id}/lessons & /api/v1/lessons/{id})."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from backend.core.dependencies import (
    get_current_user,
    get_optional_current_user,
    require_roles,
)
from backend.schemas.lesson import (
    LessonCreateRequest,
    LessonResponse,
    LessonUpdateRequest,
)
from backend.services import lesson_service
from database import get_db
from models import User

router = APIRouter(tags=["Lessons"])


@router.get(
    "/courses/{course_id}/lessons",
    response_model=list[LessonResponse],
    summary="List ordered lessons for a course",
)
def list_course_lessons(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
) -> list[LessonResponse]:
    lessons = lesson_service.list_course_lessons(db, course_id, current_user)
    return [LessonResponse.model_validate(item) for item in lessons]


@router.post(
    "/courses/{course_id}/lessons",
    response_model=LessonResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add a lesson to a course (Owning Instructor or Admin)",
)
def create_lesson(
    course_id: int,
    payload: LessonCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("instructor", "admin")),
) -> LessonResponse:
    lesson = lesson_service.create_lesson(db, course_id, payload, current_user)
    return LessonResponse.model_validate(lesson)


@router.get(
    "/lessons/{lesson_id}",
    response_model=LessonResponse,
    summary="Get lesson detail (Enrolled student, Owning Instructor, or Admin)",
)
def get_lesson(
    lesson_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> LessonResponse:
    lesson = lesson_service.get_lesson_detail(db, lesson_id, current_user)
    return LessonResponse.model_validate(lesson)


@router.patch(
    "/lessons/{lesson_id}",
    response_model=LessonResponse,
    summary="Update a lesson (Owning Instructor or Admin)",
)
def update_lesson(
    lesson_id: int,
    payload: LessonUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("instructor", "admin")),
) -> LessonResponse:
    lesson = lesson_service.update_lesson(db, lesson_id, payload, current_user)
    return LessonResponse.model_validate(lesson)


@router.delete(
    "/lessons/{lesson_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a lesson (Owning Instructor or Admin)",
)
def delete_lesson(
    lesson_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("instructor", "admin")),
) -> Response:
    lesson_service.delete_lesson(db, lesson_id, current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)

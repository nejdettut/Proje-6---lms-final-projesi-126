"""Course management API routes (/api/v1/courses)."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from backend.core.dependencies import (
    get_optional_current_user,
    require_roles,
)
from backend.schemas.course import (
    CourseCreateRequest,
    CourseResponse,
    CourseUpdateRequest,
)
from backend.services import course_service
from database import get_db
from models import User

router = APIRouter(prefix="/courses", tags=["Courses"])


@router.get(
    "",
    response_model=list[CourseResponse],
    summary="List courses with optional search and filters",
)
def list_courses(
    q: Optional[str] = Query(default=None, max_length=200),
    category: Optional[str] = Query(default=None, max_length=100),
    level: Optional[str] = Query(default=None, pattern="^(beginner|intermediate|advanced)$"),
    status_filter: Optional[str] = Query(
        default=None, alias="status", pattern="^(draft|published|archived)$"
    ),
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
) -> list[CourseResponse]:
    return course_service.list_courses(
        db,
        current_user=current_user,
        q=q,
        category=category,
        level=level,
        status_filter=status_filter,
    )


@router.get(
    "/my",
    response_model=list[CourseResponse],
    summary="List courses created by the current instructor/admin",
)
def list_my_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("instructor", "admin")),
) -> list[CourseResponse]:
    return course_service.list_my_courses(db, current_user)


@router.get(
    "/{course_id}",
    response_model=CourseResponse,
    summary="Get course details",
)
def get_course(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User | None = Depends(get_optional_current_user),
) -> CourseResponse:
    return course_service.get_course_detail(db, course_id, current_user)


@router.post(
    "",
    response_model=CourseResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new course (Instructor or Admin)",
)
def create_course(
    payload: CourseCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("instructor", "admin")),
) -> CourseResponse:
    return course_service.create_course(db, payload, current_user)


@router.patch(
    "/{course_id}",
    response_model=CourseResponse,
    summary="Update a course (Owning Instructor or Admin)",
)
def update_course(
    course_id: int,
    payload: CourseUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("instructor", "admin")),
) -> CourseResponse:
    return course_service.update_course(db, course_id, payload, current_user)


@router.delete(
    "/{course_id}",
    response_model=CourseResponse,
    summary="Archive a course (Owning Instructor or Admin)",
)
def archive_course(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("instructor", "admin")),
) -> CourseResponse:
    return course_service.archive_course(db, course_id, current_user)

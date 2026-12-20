"""Enrollment API routes (/api/v1/enrollments)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.core.dependencies import get_current_user, require_roles
from backend.schemas.enrollment import EnrollmentCreateRequest, EnrollmentResponse
from backend.services import enrollment_service
from database import get_db
from models import User

router = APIRouter(prefix="/enrollments", tags=["Enrollments"])


@router.post(
    "",
    response_model=EnrollmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Enroll the current user in a published course",
)
def enroll(
    payload: EnrollmentCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> EnrollmentResponse:
    return enrollment_service.enroll_user(db, current_user, payload.course_id)


@router.get(
    "/me",
    response_model=list[EnrollmentResponse],
    summary="List current user's enrollments",
)
def my_enrollments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[EnrollmentResponse]:
    return enrollment_service.list_my_enrollments(db, current_user)


@router.get(
    "/course/{course_id}",
    response_model=list[EnrollmentResponse],
    summary="List students enrolled in a course (Owning Instructor or Admin)",
)
def course_enrollments(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("instructor", "admin")),
) -> list[EnrollmentResponse]:
    return enrollment_service.list_course_enrollments(db, course_id, current_user)

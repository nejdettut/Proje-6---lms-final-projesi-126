"""Business logic for course enrollments."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from backend.core.exceptions import ConflictError, LMSException
from backend.schemas.enrollment import EnrollmentResponse
from backend.services.course_service import (
    ensure_course_owner_or_admin,
    get_course_or_404,
)
from backend.services.progress_service import calculate_course_progress
from models import Enrollment, User


def _serialize_enrollment(db: Session, enrollment: Enrollment) -> EnrollmentResponse:
    """Build EnrollmentResponse enriched with course info and progress stats."""
    progress = calculate_course_progress(db, enrollment.user_id, enrollment.course_id)
    course = enrollment.course
    user = enrollment.user
    return EnrollmentResponse(
        id=enrollment.id,
        user_id=enrollment.user_id,
        user_name=user.full_name if user else "",
        user_email=user.email if user else "",
        course_id=enrollment.course_id,
        course_title=course.title if course else "",
        course_category=course.category if course else "",
        course_level=course.level if course else "",
        course_status=course.status if course else "",
        enrolled_at=enrollment.enrolled_at,
        status=enrollment.status,
        progress_percentage=progress.progress_percentage,
        completed_lessons=progress.completed_lessons,
        total_published_lessons=progress.total_published_lessons,
    )


def enroll_user(db: Session, user: User, course_id: int) -> EnrollmentResponse:
    """Enroll a user in a published course, preventing duplicate enrollments."""
    course = get_course_or_404(db, course_id)
    if course.status != "published":
        raise LMSException(
            "Only published courses are open for new enrollments.",
            status_code=400,
            error_code="COURSE_NOT_OPEN",
        )

    existing = db.scalar(
        select(Enrollment).where(
            Enrollment.user_id == user.id,
            Enrollment.course_id == course_id,
        )
    )
    if existing is not None:
        raise ConflictError("You are already enrolled in this course.")

    enrollment = Enrollment(
        user_id=user.id,
        course_id=course_id,
        status="active",
    )
    db.add(enrollment)
    db.commit()
    db.refresh(enrollment)

    loaded = db.scalars(
        select(Enrollment)
        .options(joinedload(Enrollment.course), joinedload(Enrollment.user))
        .where(Enrollment.id == enrollment.id)
    ).first()
    return _serialize_enrollment(db, loaded or enrollment)


def list_my_enrollments(db: Session, user: User) -> list[EnrollmentResponse]:
    """Return all active enrollments for the authenticated user."""
    stmt = (
        select(Enrollment)
        .options(joinedload(Enrollment.course), joinedload(Enrollment.user))
        .where(Enrollment.user_id == user.id)
        .order_by(Enrollment.enrolled_at.desc())
    )
    enrollments = list(db.scalars(stmt).unique().all())
    return [_serialize_enrollment(db, e) for e in enrollments]


def list_course_enrollments(
    db: Session,
    course_id: int,
    current_user: User,
) -> list[EnrollmentResponse]:
    """Return all enrollments for a course (owning instructor or admin only)."""
    course = get_course_or_404(db, course_id)
    ensure_course_owner_or_admin(course, current_user)

    stmt = (
        select(Enrollment)
        .options(joinedload(Enrollment.course), joinedload(Enrollment.user))
        .where(Enrollment.course_id == course_id)
        .order_by(Enrollment.enrolled_at.desc())
    )
    enrollments = list(db.scalars(stmt).unique().all())
    return [_serialize_enrollment(db, e) for e in enrollments]

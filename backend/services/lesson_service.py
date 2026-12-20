"""Business logic for ordered course lessons."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.core.exceptions import NotFoundError, PermissionDeniedError
from backend.schemas.lesson import LessonCreateRequest, LessonUpdateRequest
from backend.services.course_service import (
    ensure_course_owner_or_admin,
    get_course_or_404,
)
from models import Enrollment, Lesson, User


def get_lesson_or_404(db: Session, lesson_id: int) -> Lesson:
    """Fetch a Lesson ORM record or raise NotFoundError."""
    lesson = db.get(Lesson, lesson_id)
    if lesson is None:
        raise NotFoundError("Lesson not found.")
    return lesson


def ensure_user_can_access_lesson(db: Session, lesson: Lesson, user: User) -> None:
    """Verify the user has access to read or invoke AI on a lesson."""
    course = get_course_or_404(db, lesson.course_id)
    if user.role == "admin":
        return
    if user.role == "instructor" and course.instructor_id == user.id:
        return
    if not lesson.is_published or course.status == "draft":
        raise PermissionDeniedError("This lesson is not currently published.")
    enrollment = db.scalar(
        select(Enrollment).where(
            Enrollment.user_id == user.id,
            Enrollment.course_id == course.id,
            Enrollment.status == "active",
        )
    )
    if enrollment is None:
        raise PermissionDeniedError("You must be enrolled in this course to access its lessons.")


def list_course_lessons(
    db: Session,
    course_id: int,
    current_user: User | None = None,
) -> list[Lesson]:
    """List lessons for a course ordered by `position`."""
    course = get_course_or_404(db, course_id)
    is_privileged = (
        current_user is not None
        and (
            current_user.role == "admin"
            or (current_user.role == "instructor" and course.instructor_id == current_user.id)
        )
    )
    if not is_privileged and course.status == "draft":
        raise PermissionDeniedError("You do not have access to this course.")

    stmt = select(Lesson).where(Lesson.course_id == course_id).order_by(Lesson.position.asc(), Lesson.id.asc())
    if not is_privileged:
        stmt = stmt.where(Lesson.is_published.is_(True))
    return list(db.scalars(stmt).all())


def create_lesson(
    db: Session,
    course_id: int,
    data: LessonCreateRequest,
    current_user: User,
) -> Lesson:
    """Create a new lesson in a course (owning instructor or admin)."""
    course = get_course_or_404(db, course_id)
    ensure_course_owner_or_admin(course, current_user)

    if data.position is None:
        max_pos = db.scalar(
            select(func.max(Lesson.position)).where(Lesson.course_id == course_id)
        ) or 0
        position = max_pos + 1
    else:
        position = data.position

    lesson = Lesson(
        course_id=course_id,
        title=data.title.strip(),
        content=data.content,
        video_url=data.video_url.strip() if data.video_url else None,
        document_url=data.document_url.strip() if data.document_url else None,
        position=position,
        is_published=data.is_published,
    )
    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


def get_lesson_detail(db: Session, lesson_id: int, current_user: User) -> Lesson:
    """Return a single lesson after enforcing access rules."""
    lesson = get_lesson_or_404(db, lesson_id)
    ensure_user_can_access_lesson(db, lesson, current_user)
    return lesson


def update_lesson(
    db: Session,
    lesson_id: int,
    data: LessonUpdateRequest,
    current_user: User,
) -> Lesson:
    """Update a lesson after verifying course ownership or admin role."""
    lesson = get_lesson_or_404(db, lesson_id)
    course = get_course_or_404(db, lesson.course_id)
    ensure_course_owner_or_admin(course, current_user)

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if isinstance(value, str) and field != "content":
            value = value.strip()
        setattr(lesson, field, value)

    db.add(lesson)
    db.commit()
    db.refresh(lesson)
    return lesson


def delete_lesson(db: Session, lesson_id: int, current_user: User) -> None:
    """Delete a lesson after verifying course ownership or admin role."""
    lesson = get_lesson_or_404(db, lesson_id)
    course = get_course_or_404(db, lesson.course_id)
    ensure_course_owner_or_admin(course, current_user)

    db.delete(lesson)
    db.commit()

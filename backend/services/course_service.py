"""Business logic for course creation, querying, updating, and archiving."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from backend.core.exceptions import NotFoundError, PermissionDeniedError
from backend.schemas.course import (
    CourseCreateRequest,
    CourseResponse,
    CourseUpdateRequest,
)
from models import Course, Enrollment, Lesson, User


def _serialize_course(db: Session, course: Course) -> CourseResponse:
    """Convert a Course ORM object into a CourseResponse with counts."""
    total_lessons = db.scalar(
        select(func.count(Lesson.id)).where(Lesson.course_id == course.id)
    ) or 0
    published_lessons = db.scalar(
        select(func.count(Lesson.id)).where(
            Lesson.course_id == course.id, Lesson.is_published.is_(True)
        )
    ) or 0
    enrollment_count = db.scalar(
        select(func.count(Enrollment.id)).where(
            Enrollment.course_id == course.id, Enrollment.status == "active"
        )
    ) or 0
    instructor_name = course.instructor.full_name if course.instructor else ""
    return CourseResponse(
        id=course.id,
        title=course.title,
        description=course.description,
        category=course.category,
        level=course.level,
        instructor_id=course.instructor_id,
        instructor_name=instructor_name,
        thumbnail_url=course.thumbnail_url,
        status=course.status,
        lesson_count=total_lessons,
        published_lesson_count=published_lessons,
        enrollment_count=enrollment_count,
        created_at=course.created_at,
        updated_at=course.updated_at,
    )


def ensure_course_owner_or_admin(course: Course, user: User) -> None:
    """Verify the user is either an admin or the course's owning instructor."""
    if user.role == "admin":
        return
    if user.role == "instructor" and course.instructor_id == user.id:
        return
    raise PermissionDeniedError("Only the owning instructor or an admin can modify this course.")


def list_courses(
    db: Session,
    *,
    current_user: User | None = None,
    q: str | None = None,
    category: str | None = None,
    level: str | None = None,
    status_filter: str | None = None,
) -> list[CourseResponse]:
    """List courses with role-aware status visibility and search filters."""
    stmt = select(Course).options(joinedload(Course.instructor)).order_by(Course.created_at.desc())

    is_admin = current_user is not None and current_user.role == "admin"
    if is_admin:
        if status_filter:
            stmt = stmt.where(Course.status == status_filter)
    else:
        # Non-admins see published courses in the public catalog
        stmt = stmt.where(Course.status == "published")

    if category:
        stmt = stmt.where(func.lower(Course.category) == category.strip().lower())
    if level:
        stmt = stmt.where(func.lower(Course.level) == level.strip().lower())
    if q:
        pattern = f"%{q.strip().lower()}%"
        stmt = stmt.where(
            func.lower(Course.title).like(pattern)
            | func.lower(Course.description).like(pattern)
            | func.lower(Course.category).like(pattern)
        )

    courses = list(db.scalars(stmt).unique().all())
    return [_serialize_course(db, c) for c in courses]


def list_my_courses(db: Session, current_user: User) -> list[CourseResponse]:
    """List courses authored by the authenticated instructor (or admin)."""
    stmt = (
        select(Course)
        .options(joinedload(Course.instructor))
        .where(Course.instructor_id == current_user.id)
        .order_by(Course.created_at.desc())
    )
    courses = list(db.scalars(stmt).unique().all())
    return [_serialize_course(db, c) for c in courses]


def get_course_or_404(db: Session, course_id: int) -> Course:
    """Fetch a Course ORM record or raise NotFoundError."""
    stmt = select(Course).options(joinedload(Course.instructor)).where(Course.id == course_id)
    course = db.scalars(stmt).first()
    if course is None:
        raise NotFoundError("Course not found.")
    return course


def get_course_detail(
    db: Session,
    course_id: int,
    current_user: User | None = None,
) -> CourseResponse:
    """Return course details, enforcing visibility rules for draft/archived courses."""
    course = get_course_or_404(db, course_id)
    if course.status != "published":
        if current_user is None:
            raise NotFoundError("Course not found.")
        if current_user.role != "admin" and course.instructor_id != current_user.id:
            # Enrolled students can still view an archived course they joined
            enrolled = db.scalar(
                select(Enrollment.id).where(
                    Enrollment.user_id == current_user.id,
                    Enrollment.course_id == course.id,
                )
            )
            if not (course.status == "archived" and enrolled is not None):
                raise PermissionDeniedError("You do not have access to this course.")
    return _serialize_course(db, course)


def create_course(
    db: Session,
    data: CourseCreateRequest,
    instructor: User,
) -> CourseResponse:
    """Create a new course owned by `instructor`."""
    course = Course(
        title=data.title.strip(),
        description=data.description.strip(),
        category=data.category.strip(),
        level=data.level,
        instructor_id=instructor.id,
        thumbnail_url=data.thumbnail_url.strip() if data.thumbnail_url else None,
        status=data.status,
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    return _serialize_course(db, get_course_or_404(db, course.id))


def update_course(
    db: Session,
    course_id: int,
    data: CourseUpdateRequest,
    current_user: User,
) -> CourseResponse:
    """Update course metadata after verifying ownership or admin privileges."""
    course = get_course_or_404(db, course_id)
    ensure_course_owner_or_admin(course, current_user)

    update_data = data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if isinstance(value, str):
            value = value.strip()
        setattr(course, field, value)

    db.add(course)
    db.commit()
    db.refresh(course)
    return _serialize_course(db, get_course_or_404(db, course.id))


def archive_course(
    db: Session,
    course_id: int,
    current_user: User,
) -> CourseResponse:
    """Archive a course (closing it to new enrollments)."""
    course = get_course_or_404(db, course_id)
    ensure_course_owner_or_admin(course, current_user)

    course.status = "archived"
    db.add(course)
    db.commit()
    db.refresh(course)
    return _serialize_course(db, get_course_or_404(db, course.id))

"""Business logic for lesson completion and course progress calculations."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.schemas.enrollment import (
    CourseProgressResponse,
    MyProgressSummaryResponse,
)
from backend.services.course_service import get_course_or_404
from backend.services.lesson_service import (
    ensure_user_can_access_lesson,
    get_lesson_or_404,
)
from models import Enrollment, Lesson, LessonProgress, QuizAttempt, User, utc_now


def mark_lesson_complete(
    db: Session,
    lesson_id: int,
    current_user: User,
) -> LessonProgress:
    """Mark a lesson as completed for `current_user` (idempotent)."""
    lesson = get_lesson_or_404(db, lesson_id)
    ensure_user_can_access_lesson(db, lesson, current_user)

    record = db.scalar(
        select(LessonProgress).where(
            LessonProgress.user_id == current_user.id,
            LessonProgress.lesson_id == lesson.id,
        )
    )
    if record is None:
        record = LessonProgress(
            user_id=current_user.id,
            lesson_id=lesson.id,
            is_completed=True,
            completed_at=utc_now(),
        )
        db.add(record)
    else:
        record.is_completed = True
        if record.completed_at is None:
            record.completed_at = utc_now()
        db.add(record)

    db.commit()
    db.refresh(record)
    return record


def calculate_course_progress(
    db: Session,
    user_id: int,
    course_id: int,
) -> CourseProgressResponse:
    """Compute published-lesson completion percentage for a user in a course."""
    course = get_course_or_404(db, course_id)

    published_lesson_ids = list(
        db.scalars(
            select(Lesson.id).where(
                Lesson.course_id == course_id,
                Lesson.is_published.is_(True),
            )
        ).all()
    )
    total_published = len(published_lesson_ids)

    if total_published == 0:
        return CourseProgressResponse(
            course_id=course.id,
            course_title=course.title,
            completed_lessons=0,
            total_published_lessons=0,
            progress_percentage=0.0,
            completed_lesson_ids=[],
        )

    completed_ids = list(
        db.scalars(
            select(LessonProgress.lesson_id).where(
                LessonProgress.user_id == user_id,
                LessonProgress.is_completed.is_(True),
                LessonProgress.lesson_id.in_(published_lesson_ids),
            )
        ).all()
    )
    completed_count = len(completed_ids)
    percentage = round((completed_count / total_published) * 100.0, 2)

    return CourseProgressResponse(
        course_id=course.id,
        course_title=course.title,
        completed_lessons=completed_count,
        total_published_lessons=total_published,
        progress_percentage=percentage,
        completed_lesson_ids=completed_ids,
    )


def get_my_progress_summary(
    db: Session,
    current_user: User,
) -> MyProgressSummaryResponse:
    """Aggregate overall progress and quiz score average for the current user."""
    enrollments = list(
        db.scalars(
            select(Enrollment).where(
                Enrollment.user_id == current_user.id,
                Enrollment.status == "active",
            )
        ).all()
    )
    course_progress_list: list[CourseProgressResponse] = []
    total_completed = 0
    total_published = 0

    for enr in enrollments:
        cp = calculate_course_progress(db, current_user.id, enr.course_id)
        course_progress_list.append(cp)
        total_completed += cp.completed_lessons
        total_published += cp.total_published_lessons

    overall_pct = (
        round((total_completed / total_published) * 100.0, 2)
        if total_published > 0
        else 0.0
    )

    attempts = list(
        db.scalars(
            select(QuizAttempt).where(
                QuizAttempt.user_id == current_user.id,
                QuizAttempt.max_score > 0,
            )
        ).all()
    )
    avg_quiz: float | None = None
    if attempts:
        pcts = [(a.score / a.max_score) * 100.0 for a in attempts if a.max_score > 0]
        if pcts:
            avg_quiz = round(sum(pcts) / len(pcts), 2)

    return MyProgressSummaryResponse(
        enrolled_courses_count=len(enrollments),
        completed_lessons_total=total_completed,
        total_published_lessons_enrolled=total_published,
        overall_progress_percentage=overall_pct,
        average_quiz_score=avg_quiz,
        courses=course_progress_list,
    )

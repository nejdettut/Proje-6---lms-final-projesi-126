"""Business logic for Admin and Instructor analytics dashboards."""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from models import (
    AIUsageLog,
    Course,
    Enrollment,
    Lesson,
    LessonProgress,
    Quiz,
    QuizAttempt,
    User,
)


def get_system_analytics(db: Session) -> dict[str, Any]:
    """Return platform-wide metrics for the Admin dashboard."""
    total_users = db.scalar(select(func.count(User.id))) or 0
    active_users = db.scalar(select(func.count(User.id)).where(User.is_active.is_(True))) or 0

    role_rows = db.execute(select(User.role, func.count(User.id)).group_by(User.role)).all()
    users_by_role = {role: count for role, count in role_rows}

    total_courses = db.scalar(select(func.count(Course.id))) or 0
    course_status_rows = db.execute(
        select(Course.status, func.count(Course.id)).group_by(Course.status)
    ).all()
    courses_by_status = {st: count for st, count in course_status_rows}

    total_lessons = db.scalar(select(func.count(Lesson.id))) or 0
    total_enrollments = db.scalar(select(func.count(Enrollment.id))) or 0
    total_completions = db.scalar(
        select(func.count(LessonProgress.id)).where(LessonProgress.is_completed.is_(True))
    ) or 0
    total_quizzes = db.scalar(select(func.count(Quiz.id))) or 0
    total_quiz_attempts = db.scalar(select(func.count(QuizAttempt.id))) or 0

    ai_total_requests = db.scalar(select(func.count(AIUsageLog.id))) or 0
    ai_success_requests = db.scalar(
        select(func.count(AIUsageLog.id)).where(AIUsageLog.status == "success")
    ) or 0
    ai_input_tokens = db.scalar(select(func.coalesce(func.sum(AIUsageLog.input_tokens), 0))) or 0
    ai_output_tokens = db.scalar(select(func.coalesce(func.sum(AIUsageLog.output_tokens), 0))) or 0

    ai_feature_rows = db.execute(
        select(AIUsageLog.feature, func.count(AIUsageLog.id)).group_by(AIUsageLog.feature)
    ).all()
    ai_by_feature = {feat: count for feat, count in ai_feature_rows}

    ai_provider_rows = db.execute(
        select(AIUsageLog.provider, func.count(AIUsageLog.id)).group_by(AIUsageLog.provider)
    ).all()
    ai_by_provider = {prov: count for prov, count in ai_provider_rows}

    return {
        "users": {
            "total": total_users,
            "active": active_users,
            "by_role": users_by_role,
        },
        "courses": {
            "total": total_courses,
            "by_status": courses_by_status,
            "total_lessons": total_lessons,
        },
        "learning": {
            "total_enrollments": total_enrollments,
            "completed_lessons": total_completions,
            "total_quizzes": total_quizzes,
            "total_quiz_attempts": total_quiz_attempts,
        },
        "ai": {
            "total_requests": ai_total_requests,
            "successful_requests": ai_success_requests,
            "input_tokens": int(ai_input_tokens),
            "output_tokens": int(ai_output_tokens),
            "by_feature": ai_by_feature,
            "by_provider": ai_by_provider,
        },
    }


def get_instructor_analytics(db: Session, instructor: User) -> dict[str, Any]:
    """Return instructor-scoped metrics for the Instructor dashboard."""
    course_ids = list(
        db.scalars(select(Course.id).where(Course.instructor_id == instructor.id)).all()
    )
    if not course_ids:
        return {
            "total_courses": 0,
            "published_courses": 0,
            "total_enrollments": 0,
            "total_quizzes": 0,
            "total_lessons": 0,
        }

    published_courses = db.scalar(
        select(func.count(Course.id)).where(
            Course.instructor_id == instructor.id,
            Course.status == "published",
        )
    ) or 0
    total_enrollments = db.scalar(
        select(func.count(Enrollment.id)).where(Enrollment.course_id.in_(course_ids))
    ) or 0
    total_quizzes = db.scalar(
        select(func.count(Quiz.id)).where(Quiz.course_id.in_(course_ids))
    ) or 0
    total_lessons = db.scalar(
        select(func.count(Lesson.id)).where(Lesson.course_id.in_(course_ids))
    ) or 0

    return {
        "total_courses": len(course_ids),
        "published_courses": published_courses,
        "total_enrollments": total_enrollments,
        "total_quizzes": total_quizzes,
        "total_lessons": total_lessons,
    }

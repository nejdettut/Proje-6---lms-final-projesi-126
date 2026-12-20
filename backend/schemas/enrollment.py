"""Pydantic schemas for enrollments and learning progress."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class EnrollmentCreateRequest(BaseModel):
    """Payload to enroll in a course."""

    course_id: int = Field(..., ge=1)


class EnrollmentResponse(BaseModel):
    """Enrollment details with course and user summary."""

    id: int
    user_id: int
    user_name: str = ""
    user_email: str = ""
    course_id: int
    course_title: str = ""
    course_category: str = ""
    course_level: str = ""
    course_status: str = ""
    enrolled_at: datetime
    status: str
    progress_percentage: float = 0.0
    completed_lessons: int = 0
    total_published_lessons: int = 0

    model_config = ConfigDict(from_attributes=True)


class LessonProgressResponse(BaseModel):
    """Completion record for a single lesson."""

    id: int
    user_id: int
    lesson_id: int
    is_completed: bool
    completed_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class CourseProgressResponse(BaseModel):
    """Aggregated progress for a user in a specific course."""

    course_id: int
    course_title: str
    completed_lessons: int
    total_published_lessons: int
    progress_percentage: float
    completed_lesson_ids: list[int]


class MyProgressSummaryResponse(BaseModel):
    """Overall learning progress summary for the authenticated user."""

    enrolled_courses_count: int
    completed_lessons_total: int
    total_published_lessons_enrolled: int
    overall_progress_percentage: float
    average_quiz_score: Optional[float] = None
    courses: list[CourseProgressResponse]

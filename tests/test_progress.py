"""Tests for lesson completion idempotency and course/overall progress calculations."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from models import LessonProgress


def _setup_course_and_enroll(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
    *,
    title: str,
) -> int:
    course_resp = client.post(
        "/api/v1/courses",
        json={
            "title": title,
            "description": "Course for progress testing",
            "category": "Testing",
            "level": "beginner",
            "status": "published",
        },
        headers=instructor_headers,
    )
    assert course_resp.status_code == 201
    course_id = course_resp.json()["id"]

    enroll_resp = client.post(
        "/api/v1/enrollments",
        json={"course_id": course_id},
        headers=student_headers,
    )
    assert enroll_resp.status_code == 201
    return course_id


def _add_lesson(
    client: TestClient,
    instructor_headers: dict[str, str],
    course_id: int,
    *,
    title: str,
    is_published: bool = True,
) -> int:
    resp = client.post(
        f"/api/v1/courses/{course_id}/lessons",
        json={
            "title": title,
            "content": f"Content for {title}",
            "is_published": is_published,
        },
        headers=instructor_headers,
    )
    assert resp.status_code == 201
    return resp.json()["id"]


def test_mark_lesson_complete_is_idempotent(
    client: TestClient,
    db_session: Session,
    instructor_headers: dict[str, str],
    student_user,
    student_headers: dict[str, str],
) -> None:
    course_id = _setup_course_and_enroll(
        client, instructor_headers, student_headers, title="Idempotency Course"
    )
    lesson_id = _add_lesson(
        client, instructor_headers, course_id, title="Lesson 1", is_published=True
    )

    first = client.post(
        f"/api/v1/progress/lessons/{lesson_id}/complete",
        headers=student_headers,
    )
    assert first.status_code == 200
    first_data = first.json()
    assert first_data["is_completed"] is True
    assert first_data["completed_at"] is not None

    second = client.post(
        f"/api/v1/progress/lessons/{lesson_id}/complete",
        headers=student_headers,
    )
    assert second.status_code == 200
    second_data = second.json()
    assert second_data["id"] == first_data["id"]
    assert second_data["is_completed"] is True

    records = list(
        db_session.scalars(
            select(LessonProgress).where(
                LessonProgress.user_id == student_user.id,
                LessonProgress.lesson_id == lesson_id,
            )
        ).all()
    )
    assert len(records) == 1


def test_course_progress_excludes_unpublished_lessons(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
) -> None:
    course_id = _setup_course_and_enroll(
        client, instructor_headers, student_headers, title="Published Only Progress"
    )
    pub_1 = _add_lesson(
        client, instructor_headers, course_id, title="Published 1", is_published=True
    )
    _add_lesson(
        client, instructor_headers, course_id, title="Published 2", is_published=True
    )
    _add_lesson(
        client, instructor_headers, course_id, title="Hidden Draft", is_published=False
    )

    client.post(
        f"/api/v1/progress/lessons/{pub_1}/complete",
        headers=student_headers,
    )

    progress_resp = client.get(
        f"/api/v1/progress/courses/{course_id}", headers=student_headers
    )
    assert progress_resp.status_code == 200
    data = progress_resp.json()
    assert data["total_published_lessons"] == 2
    assert data["completed_lessons"] == 1
    assert data["progress_percentage"] == 50.0
    assert data["completed_lesson_ids"] == [pub_1]


def test_course_with_zero_lessons_returns_zero_percent(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
) -> None:
    course_id = _setup_course_and_enroll(
        client, instructor_headers, student_headers, title="Empty Course"
    )

    progress_resp = client.get(
        f"/api/v1/progress/courses/{course_id}", headers=student_headers
    )
    assert progress_resp.status_code == 200
    data = progress_resp.json()
    assert data["total_published_lessons"] == 0
    assert data["completed_lessons"] == 0
    assert data["progress_percentage"] == 0.0
    assert data["completed_lesson_ids"] == []


def test_progress_me_summary_aggregates_across_courses(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
) -> None:
    course_1 = _setup_course_and_enroll(
        client, instructor_headers, student_headers, title="Course One"
    )
    c1_l1 = _add_lesson(
        client, instructor_headers, course_1, title="C1 L1", is_published=True
    )
    c1_l2 = _add_lesson(
        client, instructor_headers, course_1, title="C1 L2", is_published=True
    )

    course_2 = _setup_course_and_enroll(
        client, instructor_headers, student_headers, title="Course Two"
    )
    _add_lesson(
        client, instructor_headers, course_2, title="C2 L1", is_published=True
    )
    _add_lesson(
        client, instructor_headers, course_2, title="C2 L2", is_published=True
    )

    # Complete 1 of 4 total published lessons across 2 enrolled courses (25.0%)
    client.post(
        f"/api/v1/progress/lessons/{c1_l1}/complete",
        headers=student_headers,
    )
    # Complete a second lesson in course 1 -> 2 of 4 total (50.0%)
    client.post(
        f"/api/v1/progress/lessons/{c1_l2}/complete",
        headers=student_headers,
    )

    summary_resp = client.get("/api/v1/progress/me", headers=student_headers)
    assert summary_resp.status_code == 200
    summary = summary_resp.json()
    assert summary["enrolled_courses_count"] == 2
    assert summary["completed_lessons_total"] == 2
    assert summary["total_published_lessons_enrolled"] == 4
    assert summary["overall_progress_percentage"] == 50.0
    assert len(summary["courses"]) == 2

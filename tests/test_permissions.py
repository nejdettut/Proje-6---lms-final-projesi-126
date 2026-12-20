"""Cross-role permission and resource isolation security matrix tests."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _seed_instructor_course_and_lesson(
    client: TestClient,
    instructor_headers: dict[str, str],
) -> tuple[int, int, int]:
    course_resp = client.post(
        "/api/v1/courses",
        json={
            "title": "Security Matrix Course",
            "description": "Course owned by primary instructor.",
            "category": "Security",
            "level": "intermediate",
            "status": "published",
        },
        headers=instructor_headers,
    )
    assert course_resp.status_code == 201
    course_id = course_resp.json()["id"]

    lesson_resp = client.post(
        f"/api/v1/courses/{course_id}/lessons",
        json={
            "title": "Access Control Lesson",
            "content": "RBAC and ownership checks.",
            "is_published": True,
        },
        headers=instructor_headers,
    )
    assert lesson_resp.status_code == 201
    lesson_id = lesson_resp.json()["id"]

    quiz_resp = client.post(
        "/api/v1/quizzes",
        json={
            "course_id": course_id,
            "lesson_id": lesson_id,
            "title": "RBAC Quiz",
            "questions": [
                {
                    "question_text": "Who can access /analytics/system?",
                    "options": ["Admin", "Student", "Public"],
                    "correct_answer": 0,
                    "explanation": "Admin only.",
                    "points": 1.0,
                }
            ],
        },
        headers=instructor_headers,
    )
    assert quiz_resp.status_code == 201
    quiz_id = quiz_resp.json()["id"]

    return course_id, lesson_id, quiz_id


def test_student_forbidden_from_admin_and_instructor_endpoints(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_user,
    student_headers: dict[str, str],
) -> None:
    course_id, lesson_id, _ = _seed_instructor_course_and_lesson(
        client, instructor_headers
    )

    assert client.get("/api/v1/users", headers=student_headers).status_code == 403
    assert (
        client.patch(
            f"/api/v1/users/{student_user.id}",
            json={"role": "admin"},
            headers=student_headers,
        ).status_code
        == 403
    )
    assert (
        client.get("/api/v1/analytics/system", headers=student_headers).status_code
        == 403
    )
    assert (
        client.get("/api/v1/analytics/instructor", headers=student_headers).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/ai/generate-quiz",
            json={"lesson_content": "Some lesson text", "num_questions": 2},
            headers=student_headers,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/courses",
            json={"title": "Student Course", "category": "General"},
            headers=student_headers,
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/courses/{course_id}/lessons",
            json={"title": "Student Lesson", "content": "Nope"},
            headers=student_headers,
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/lessons/{lesson_id}",
            json={"title": "Nope"},
            headers=student_headers,
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/enrollments/course/{course_id}", headers=student_headers
        ).status_code
        == 403
    )


def test_instructor_cannot_access_system_analytics_or_other_instructor_resources(
    client: TestClient,
    instructor_headers: dict[str, str],
    other_instructor_headers: dict[str, str],
) -> None:
    course_id, lesson_id, quiz_id = _seed_instructor_course_and_lesson(
        client, instructor_headers
    )

    # Admin-only endpoints blocked for instructors
    assert (
        client.get("/api/v1/users", headers=other_instructor_headers).status_code
        == 403
    )
    assert (
        client.get(
            "/api/v1/analytics/system", headers=other_instructor_headers
        ).status_code
        == 403
    )

    # Other instructor's course mutations blocked
    assert (
        client.patch(
            f"/api/v1/courses/{course_id}",
            json={"title": "Tampered"},
            headers=other_instructor_headers,
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/v1/courses/{course_id}", headers=other_instructor_headers
        ).status_code
        == 403
    )

    # Other instructor's lesson operations blocked
    assert (
        client.post(
            f"/api/v1/courses/{course_id}/lessons",
            json={"title": "Injected Lesson", "content": "x"},
            headers=other_instructor_headers,
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/lessons/{lesson_id}", headers=other_instructor_headers
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/lessons/{lesson_id}",
            json={"title": "Tampered Lesson"},
            headers=other_instructor_headers,
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/v1/lessons/{lesson_id}", headers=other_instructor_headers
        ).status_code
        == 403
    )

    # Other instructor's enrollments and quiz creation/access blocked
    assert (
        client.get(
            f"/api/v1/enrollments/course/{course_id}",
            headers=other_instructor_headers,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/quizzes",
            json={
                "course_id": course_id,
                "title": "Hijacked Quiz",
                "questions": [
                    {
                        "question_text": "Q1?",
                        "options": ["A", "B"],
                        "correct_answer": 0,
                    }
                ],
            },
            headers=other_instructor_headers,
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/quizzes/{quiz_id}", headers=other_instructor_headers
        ).status_code
        == 403
    )


def test_unenrolled_student_cannot_access_lessons_progress_quizzes_or_tutor(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
) -> None:
    course_id, lesson_id, quiz_id = _seed_instructor_course_and_lesson(
        client, instructor_headers
    )

    assert (
        client.get(f"/api/v1/lessons/{lesson_id}", headers=student_headers).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/progress/lessons/{lesson_id}/complete",
            headers=student_headers,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/ai/tutor",
            json={"question": "Help me with this lesson", "lesson_id": lesson_id},
            headers=student_headers,
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/ai/summarize",
            json={"lesson_id": lesson_id},
            headers=student_headers,
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/quizzes/course/{course_id}", headers=student_headers
        ).status_code
        == 403
    )
    assert (
        client.get(f"/api/v1/quizzes/{quiz_id}", headers=student_headers).status_code
        == 403
    )


def test_admin_can_access_privileged_endpoints(
    client: TestClient,
    admin_headers: dict[str, str],
    instructor_headers: dict[str, str],
) -> None:
    course_id, lesson_id, _ = _seed_instructor_course_and_lesson(
        client, instructor_headers
    )

    assert client.get("/api/v1/users", headers=admin_headers).status_code == 200
    assert (
        client.get("/api/v1/analytics/system", headers=admin_headers).status_code == 200
    )
    assert (
        client.get("/api/v1/analytics/instructor", headers=admin_headers).status_code
        == 200
    )
    assert (
        client.get(
            f"/api/v1/enrollments/course/{course_id}", headers=admin_headers
        ).status_code
        == 200
    )
    assert (
        client.get(f"/api/v1/lessons/{lesson_id}", headers=admin_headers).status_code
        == 200
    )

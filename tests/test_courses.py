"""Tests for course management, visibility, archiving, and lesson CRUD."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _create_course(
    client: TestClient,
    headers: dict[str, str],
    *,
    title: str = "Python Fundamentals",
    description: str = "Learn core Python programming.",
    category: str = "Programming",
    level: str = "beginner",
    status: str = "published",
) -> dict:
    resp = client.post(
        "/api/v1/courses",
        json={
            "title": title,
            "description": description,
            "category": category,
            "level": level,
            "status": status,
        },
        headers=headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def test_instructor_creates_course_and_student_cannot(
    client: TestClient,
    instructor_user,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
) -> None:
    created = _create_course(client, instructor_headers)
    assert created["title"] == "Python Fundamentals"
    assert created["instructor_id"] == instructor_user.id
    assert created["status"] == "published"

    forbidden = client.post(
        "/api/v1/courses",
        json={
            "title": "Unauthorized Course",
            "description": "Should fail",
            "category": "Programming",
            "level": "beginner",
            "status": "draft",
        },
        headers=student_headers,
    )
    assert forbidden.status_code == 403
    assert forbidden.json()["error_code"] == "FORBIDDEN"


def test_course_update_ownership_and_admin_override(
    client: TestClient,
    instructor_headers: dict[str, str],
    other_instructor_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    course = _create_course(client, instructor_headers, title="Original Title")
    course_id = course["id"]

    # Owning instructor can update
    own_update = client.patch(
        f"/api/v1/courses/{course_id}",
        json={"title": "Updated By Owner"},
        headers=instructor_headers,
    )
    assert own_update.status_code == 200
    assert own_update.json()["title"] == "Updated By Owner"

    # Another instructor cannot update
    other_update = client.patch(
        f"/api/v1/courses/{course_id}",
        json={"title": "Hijacked Title"},
        headers=other_instructor_headers,
    )
    assert other_update.status_code == 403
    assert other_update.json()["error_code"] == "FORBIDDEN"

    # Admin can update any course
    admin_update = client.patch(
        f"/api/v1/courses/{course_id}",
        json={"title": "Updated By Admin", "level": "intermediate"},
        headers=admin_headers,
    )
    assert admin_update.status_code == 200
    assert admin_update.json()["title"] == "Updated By Admin"
    assert admin_update.json()["level"] == "intermediate"


def test_course_list_returns_published_with_search_and_filters(
    client: TestClient,
    instructor_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    _create_course(
        client,
        instructor_headers,
        title="FastAPI Mastery",
        description="Build APIs with FastAPI and SQLAlchemy.",
        category="Backend",
        level="intermediate",
        status="published",
    )
    _create_course(
        client,
        instructor_headers,
        title="Data Science Intro",
        description="Explore pandas and data analysis.",
        category="Data",
        level="beginner",
        status="published",
    )
    _create_course(
        client,
        instructor_headers,
        title="Secret Draft Course",
        description="Not published yet.",
        category="Backend",
        level="beginner",
        status="draft",
    )

    # Public catalog excludes draft courses
    public_list = client.get("/api/v1/courses")
    assert public_list.status_code == 200
    titles = [c["title"] for c in public_list.json()]
    assert "FastAPI Mastery" in titles
    assert "Data Science Intro" in titles
    assert "Secret Draft Course" not in titles

    # Search query `q`
    search_resp = client.get("/api/v1/courses", params={"q": "fastapi"})
    assert search_resp.status_code == 200
    assert [c["title"] for c in search_resp.json()] == ["FastAPI Mastery"]

    # Category + level filters
    filter_resp = client.get(
        "/api/v1/courses", params={"category": "Data", "level": "beginner"}
    )
    assert filter_resp.status_code == 200
    assert [c["title"] for c in filter_resp.json()] == ["Data Science Intro"]

    # Admin can explicitly filter drafts
    admin_drafts = client.get(
        "/api/v1/courses", params={"status": "draft"}, headers=admin_headers
    )
    assert admin_drafts.status_code == 200
    assert [c["title"] for c in admin_drafts.json()] == ["Secret Draft Course"]


def test_archiving_course_closes_new_enrollments(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
) -> None:
    course = _create_course(client, instructor_headers, status="published")
    course_id = course["id"]

    archive_resp = client.delete(
        f"/api/v1/courses/{course_id}", headers=instructor_headers
    )
    assert archive_resp.status_code == 200
    assert archive_resp.json()["status"] == "archived"

    enroll_resp = client.post(
        "/api/v1/enrollments",
        json={"course_id": course_id},
        headers=student_headers,
    )
    assert enroll_resp.status_code == 400
    assert enroll_resp.json()["error_code"] == "COURSE_NOT_OPEN"


def test_lesson_crud_ordering_and_visibility(
    client: TestClient,
    instructor_headers: dict[str, str],
    other_instructor_headers: dict[str, str],
    student_headers: dict[str, str],
) -> None:
    course = _create_course(client, instructor_headers, status="published")
    course_id = course["id"]

    # Enroll student so they can view published lessons
    enroll_resp = client.post(
        "/api/v1/enrollments",
        json={"course_id": course_id},
        headers=student_headers,
    )
    assert enroll_resp.status_code == 201

    # Create lessons out of order using explicit positions + auto position
    l2 = client.post(
        f"/api/v1/courses/{course_id}/lessons",
        json={
            "title": "Lesson Two",
            "content": "Second lesson content",
            "position": 2,
            "is_published": True,
        },
        headers=instructor_headers,
    )
    assert l2.status_code == 201

    l1 = client.post(
        f"/api/v1/courses/{course_id}/lessons",
        json={
            "title": "Lesson One",
            "content": "First lesson content",
            "position": 1,
            "is_published": True,
        },
        headers=instructor_headers,
    )
    assert l1.status_code == 201

    l3_draft = client.post(
        f"/api/v1/courses/{course_id}/lessons",
        json={
            "title": "Lesson Three (Draft)",
            "content": "Unpublished content",
            "is_published": False,
        },
        headers=instructor_headers,
    )
    assert l3_draft.status_code == 201
    assert l3_draft.json()["position"] == 3

    # Owning instructor sees all 3 lessons ordered by position
    inst_lessons = client.get(
        f"/api/v1/courses/{course_id}/lessons", headers=instructor_headers
    )
    assert inst_lessons.status_code == 200
    assert [item["title"] for item in inst_lessons.json()] == [
        "Lesson One",
        "Lesson Two",
        "Lesson Three (Draft)",
    ]

    # Enrolled student sees only published lessons in order
    student_lessons = client.get(
        f"/api/v1/courses/{course_id}/lessons", headers=student_headers
    )
    assert student_lessons.status_code == 200
    assert [item["title"] for item in student_lessons.json()] == [
        "Lesson One",
        "Lesson Two",
    ]

    # Enrolled student cannot view unpublished lesson detail directly
    draft_id = l3_draft.json()["id"]
    draft_detail = client.get(
        f"/api/v1/lessons/{draft_id}", headers=student_headers
    )
    assert draft_detail.status_code == 403

    # Other instructor cannot update or delete lesson
    lesson_one_id = l1.json()["id"]
    forbidden_patch = client.patch(
        f"/api/v1/lessons/{lesson_one_id}",
        json={"title": "Tampered"},
        headers=other_instructor_headers,
    )
    assert forbidden_patch.status_code == 403

    # Owning instructor updates and deletes a lesson
    updated = client.patch(
        f"/api/v1/lessons/{lesson_one_id}",
        json={"title": "Lesson One Revised"},
        headers=instructor_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Lesson One Revised"

    deleted = client.delete(
        f"/api/v1/lessons/{draft_id}", headers=instructor_headers
    )
    assert deleted.status_code == 204

    remaining = client.get(
        f"/api/v1/courses/{course_id}/lessons", headers=instructor_headers
    )
    assert len(remaining.json()) == 2

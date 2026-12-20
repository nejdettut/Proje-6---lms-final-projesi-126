"""Tests for course enrollment, duplicate prevention, and roster visibility."""

from __future__ import annotations

from fastapi.testclient import TestClient


def _create_published_course(
    client: TestClient, headers: dict[str, str], title: str = "SQL Mastery"
) -> dict:
    resp = client.post(
        "/api/v1/courses",
        json={
            "title": title,
            "description": "Databases and SQL.",
            "category": "Databases",
            "level": "beginner",
            "status": "published",
        },
        headers=headers,
    )
    assert resp.status_code == 201
    return resp.json()


def test_student_enrolls_in_published_course_and_duplicate_rejected(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_user,
    student_headers: dict[str, str],
) -> None:
    course = _create_published_course(client, instructor_headers)

    first = client.post(
        "/api/v1/enrollments",
        json={"course_id": course["id"]},
        headers=student_headers,
    )
    assert first.status_code == 201
    data = first.json()
    assert data["user_id"] == student_user.id
    assert data["course_id"] == course["id"]
    assert data["status"] == "active"

    duplicate = client.post(
        "/api/v1/enrollments",
        json={"course_id": course["id"]},
        headers=student_headers,
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error_code"] == "CONFLICT"


def test_student_views_own_enrollments_only(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_user,
    student_headers: dict[str, str],
    other_student_headers: dict[str, str],
) -> None:
    course_a = _create_published_course(client, instructor_headers, title="Course A")
    course_b = _create_published_course(client, instructor_headers, title="Course B")

    assert (
        client.post(
            "/api/v1/enrollments",
            json={"course_id": course_a["id"]},
            headers=student_headers,
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/enrollments",
            json={"course_id": course_b["id"]},
            headers=other_student_headers,
        ).status_code
        == 201
    )

    my_enr = client.get("/api/v1/enrollments/me", headers=student_headers)
    assert my_enr.status_code == 200
    items = my_enr.json()
    assert len(items) == 1
    assert items[0]["user_id"] == student_user.id
    assert items[0]["course_id"] == course_a["id"]


def test_course_enrollment_roster_permissions(
    client: TestClient,
    instructor_headers: dict[str, str],
    other_instructor_headers: dict[str, str],
    student_user,
    student_headers: dict[str, str],
    other_student_user,
    other_student_headers: dict[str, str],
) -> None:
    course = _create_published_course(client, instructor_headers)
    course_id = course["id"]

    client.post(
        "/api/v1/enrollments",
        json={"course_id": course_id},
        headers=student_headers,
    )
    client.post(
        "/api/v1/enrollments",
        json={"course_id": course_id},
        headers=other_student_headers,
    )

    # Student cannot view enrolled student roster
    student_attempt = client.get(
        f"/api/v1/enrollments/course/{course_id}", headers=student_headers
    )
    assert student_attempt.status_code == 403
    assert student_attempt.json()["error_code"] == "FORBIDDEN"

    # Unrelated instructor cannot view roster
    other_inst_attempt = client.get(
        f"/api/v1/enrollments/course/{course_id}", headers=other_instructor_headers
    )
    assert other_inst_attempt.status_code == 403

    # Owning instructor can view all enrolled students
    owner_resp = client.get(
        f"/api/v1/enrollments/course/{course_id}", headers=instructor_headers
    )
    assert owner_resp.status_code == 200
    enrolled_user_ids = {item["user_id"] for item in owner_resp.json()}
    assert enrolled_user_ids == {student_user.id, other_student_user.id}

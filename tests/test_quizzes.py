"""Tests for quiz creation, answer-key protection, grading, persistence, and attempt isolation."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from models import QuizAnswer, QuizAttempt


def _create_course_and_quiz(
    client: TestClient,
    instructor_headers: dict[str, str],
) -> tuple[int, dict]:
    course_resp = client.post(
        "/api/v1/courses",
        json={
            "title": "Algorithms 101",
            "description": "Core algorithms",
            "category": "CS",
            "level": "beginner",
            "status": "published",
        },
        headers=instructor_headers,
    )
    assert course_resp.status_code == 201
    course_id = course_resp.json()["id"]

    quiz_resp = client.post(
        "/api/v1/quizzes",
        json={
            "course_id": course_id,
            "title": "Big-O Basics Quiz",
            "is_ai_generated": False,
            "questions": [
                {
                    "question_text": "What is binary search time complexity?",
                    "options": ["O(1)", "O(log n)", "O(n)", "O(n^2)"],
                    "correct_answer": 1,
                    "explanation": "Binary search halves the search space each step.",
                    "points": 2.0,
                },
                {
                    "question_text": "Which structure follows FIFO order?",
                    "options": ["Stack", "Queue", "Tree", "Heap"],
                    "correct_answer": 1,
                    "explanation": "Queue processes elements First-In-First-Out.",
                    "points": 1.0,
                },
            ],
        },
        headers=instructor_headers,
    )
    assert quiz_resp.status_code == 201
    return course_id, quiz_resp.json()


def test_student_gets_quiz_without_correct_answer_leaked(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
) -> None:
    course_id, quiz = _create_course_and_quiz(client, instructor_headers)
    quiz_id = quiz["id"]

    # Instructor detail includes correct_answer
    assert quiz["questions"][0]["correct_answer"] == 1

    # Enroll student
    assert (
        client.post(
            "/api/v1/enrollments",
            json={"course_id": course_id},
            headers=student_headers,
        ).status_code
        == 201
    )

    student_quiz = client.get(
        f"/api/v1/quizzes/{quiz_id}", headers=student_headers
    )
    assert student_quiz.status_code == 200
    questions = student_quiz.json()["questions"]
    assert len(questions) == 2
    for q in questions:
        assert q["correct_answer"] is None
        assert q["explanation"] is None


def test_submit_quiz_grades_accurately_and_persists_in_db(
    client: TestClient,
    db_session: Session,
    instructor_headers: dict[str, str],
    student_user,
    student_headers: dict[str, str],
) -> None:
    course_id, quiz = _create_course_and_quiz(client, instructor_headers)
    quiz_id = quiz["id"]
    q1_id = quiz["questions"][0]["id"]
    q2_id = quiz["questions"][1]["id"]

    client.post(
        "/api/v1/enrollments",
        json={"course_id": course_id},
        headers=student_headers,
    )

    # Answer q1 correctly (2.0 pts) and q2 incorrectly (0.0 pts) -> 2.0 / 3.0 = 66.67%
    submit_resp = client.post(
        f"/api/v1/quizzes/{quiz_id}/submit",
        json={
            "answers": [
                {"question_id": q1_id, "selected_option": 1},
                {"question_id": q2_id, "selected_option": 0},
            ]
        },
        headers=student_headers,
    )
    assert submit_resp.status_code == 200
    result = submit_resp.json()
    assert result["quiz_id"] == quiz_id
    assert result["user_id"] == student_user.id
    assert result["score"] == 2.0
    assert result["max_score"] == 3.0
    assert result["percentage"] == 66.67

    answers_by_q = {a["question_id"]: a for a in result["answers"]}
    assert answers_by_q[q1_id]["is_correct"] is True
    assert answers_by_q[q1_id]["earned_points"] == 2.0
    assert (
        answers_by_q[q1_id]["explanation"]
        == "Binary search halves the search space each step."
    )
    assert answers_by_q[q2_id]["is_correct"] is False
    assert answers_by_q[q2_id]["earned_points"] == 0.0
    assert (
        answers_by_q[q2_id]["explanation"]
        == "Queue processes elements First-In-First-Out."
    )

    # Verify DB persistence
    attempts = list(
        db_session.scalars(
            select(QuizAttempt).where(
                QuizAttempt.quiz_id == quiz_id,
                QuizAttempt.user_id == student_user.id,
            )
        ).all()
    )
    assert len(attempts) == 1
    assert attempts[0].score == 2.0
    assert attempts[0].max_score == 3.0

    saved_answers = list(
        db_session.scalars(
            select(QuizAnswer).where(QuizAnswer.attempt_id == attempts[0].id)
        ).all()
    )
    assert len(saved_answers) == 2


def test_student_only_sees_own_results_and_my_attempts_works(
    client: TestClient,
    instructor_headers: dict[str, str],
    student_user,
    student_headers: dict[str, str],
    other_student_user,
    other_student_headers: dict[str, str],
) -> None:
    course_id, quiz = _create_course_and_quiz(client, instructor_headers)
    quiz_id = quiz["id"]
    q1_id = quiz["questions"][0]["id"]
    q2_id = quiz["questions"][1]["id"]

    for hdrs in (student_headers, other_student_headers):
        client.post(
            "/api/v1/enrollments",
            json={"course_id": course_id},
            headers=hdrs,
        )

    client.post(
        f"/api/v1/quizzes/{quiz_id}/submit",
        json={
            "answers": [
                {"question_id": q1_id, "selected_option": 1},
                {"question_id": q2_id, "selected_option": 1},
            ]
        },
        headers=student_headers,
    )
    client.post(
        f"/api/v1/quizzes/{quiz_id}/submit",
        json={
            "answers": [
                {"question_id": q1_id, "selected_option": 0},
                {"question_id": q2_id, "selected_option": 0},
            ]
        },
        headers=other_student_headers,
    )

    # Student 1 only sees Student 1's attempts
    s1_results = client.get(
        f"/api/v1/quizzes/{quiz_id}/results", headers=student_headers
    )
    assert s1_results.status_code == 200
    assert len(s1_results.json()) == 1
    assert s1_results.json()[0]["user_id"] == student_user.id
    assert s1_results.json()[0]["score"] == 3.0

    # Student 2 only sees Student 2's attempts
    s2_results = client.get(
        f"/api/v1/quizzes/{quiz_id}/results", headers=other_student_headers
    )
    assert s2_results.status_code == 200
    assert len(s2_results.json()) == 1
    assert s2_results.json()[0]["user_id"] == other_student_user.id
    assert s2_results.json()[0]["score"] == 0.0

    # Owning instructor sees all attempts
    inst_results = client.get(
        f"/api/v1/quizzes/{quiz_id}/results", headers=instructor_headers
    )
    assert inst_results.status_code == 200
    assert len(inst_results.json()) == 2

    # /quizzes/my-attempts returns only current student's attempts
    my_attempts = client.get("/api/v1/quizzes/my-attempts", headers=student_headers)
    assert my_attempts.status_code == 200
    assert len(my_attempts.json()) == 1
    assert my_attempts.json()[0]["user_id"] == student_user.id

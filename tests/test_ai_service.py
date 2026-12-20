"""Tests for AI endpoints, error handling, AIUsageLog persistence, and provider fallback."""

from __future__ import annotations

import json

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from models import AIUsageLog
from tests.conftest import MockAIProvider


def _create_course_and_lesson(
    client: TestClient,
    instructor_headers: dict[str, str],
) -> tuple[int, int]:
    course_resp = client.post(
        "/api/v1/courses",
        json={
            "title": "AI Foundations",
            "description": "Introduction to machine learning.",
            "category": "AI",
            "level": "beginner",
            "status": "published",
        },
        headers=instructor_headers,
    )
    assert course_resp.status_code == 201
    course_id = course_resp.json()["id"]

    lesson_resp = client.post(
        f"/api/v1/courses/{course_id}/lessons",
        json={
            "title": "Gradient Descent",
            "content": "Gradient descent iteratively minimizes a loss function.",
            "is_published": True,
        },
        headers=instructor_headers,
    )
    assert lesson_resp.status_code == 201
    return course_id, lesson_resp.json()["id"]


def test_summarize_success_and_usage_log_persisted(
    client: TestClient,
    db_session: Session,
    set_ai_providers,
    student_user,
    student_headers: dict[str, str],
) -> None:
    summary_payload = {
        "short_summary": "Gradient descent finds function minima iteratively.",
        "key_concepts": ["Gradient", "Learning rate"],
        "important_points": ["Step size matters"],
        "learning_outcomes": ["Explain gradient descent"],
    }
    set_ai_providers(
        gemini=MockAIProvider(
            provider_name="gemini",
            model_name="mock-gemini-pro",
            response_text=json.dumps(summary_payload),
            input_tokens=150,
            output_tokens=80,
        )
    )

    resp = client.post(
        "/api/v1/ai/summarize",
        json={
            "lesson_title": "Gradient Descent",
            "lesson_content": "Gradient descent is an optimization algorithm.",
            "length": "short",
            "level": "beginner",
            "language": "en",
        },
        headers=student_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["summary"]["short_summary"] == summary_payload["short_summary"]
    assert data["summary"]["key_concepts"] == ["Gradient", "Learning rate"]
    assert data["provider"] == "gemini"
    assert data["model_name"] == "mock-gemini-pro"

    logs = list(
        db_session.scalars(
            select(AIUsageLog).where(AIUsageLog.user_id == student_user.id)
        ).all()
    )
    assert len(logs) == 1
    assert logs[0].feature == "summarize"
    assert logs[0].status == "success"
    assert logs[0].input_tokens == 150
    assert logs[0].output_tokens == 80


def test_generate_quiz_instructor_only(
    client: TestClient,
    set_ai_providers,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
) -> None:
    quiz_json = {
        "questions": [
            {
                "question": "What does gradient descent minimize?",
                "options": ["Loss function", "Dataset size", "Batch count", "Epoch"],
                "correct_answer": 0,
                "explanation": "It updates weights to minimize loss.",
                "difficulty": "easy",
            }
        ]
    }
    set_ai_providers(
        gemini=MockAIProvider(
            provider_name="gemini",
            response_text=json.dumps(quiz_json),
        )
    )

    student_resp = client.post(
        "/api/v1/ai/generate-quiz",
        json={"lesson_content": "Gradient descent minimizes loss.", "num_questions": 1},
        headers=student_headers,
    )
    assert student_resp.status_code == 403
    assert student_resp.json()["error_code"] == "FORBIDDEN"

    inst_resp = client.post(
        "/api/v1/ai/generate-quiz",
        json={"lesson_content": "Gradient descent minimizes loss.", "num_questions": 1},
        headers=instructor_headers,
    )
    assert inst_resp.status_code == 200
    assert len(inst_resp.json()["questions"]) == 1
    assert inst_resp.json()["questions"][0]["correct_answer"] == 0


def test_analyze_answer_returns_structured_feedback(
    client: TestClient,
    set_ai_providers,
    student_headers: dict[str, str],
) -> None:
    analysis_json = {
        "score": 85,
        "strengths": ["Clear definition of learning rate"],
        "improvements": ["Mention convergence conditions"],
        "feedback": "Strong answer overall.",
    }
    set_ai_providers(
        gemini=MockAIProvider(
            provider_name="gemini",
            response_text=json.dumps(analysis_json),
        )
    )

    resp = client.post(
        "/api/v1/ai/analyze-answer",
        json={
            "question": "Explain learning rate.",
            "reference_answer": "Learning rate controls step size during updates.",
            "student_answer": "It sets how big each gradient step is.",
            "language": "en",
        },
        headers=student_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["analysis"]["score"] == 85
    assert data["analysis"]["feedback"] == "Strong answer overall."


def test_tutor_enforces_lesson_access_check(
    client: TestClient,
    set_ai_providers,
    instructor_headers: dict[str, str],
    student_headers: dict[str, str],
) -> None:
    set_ai_providers(
        gemini=MockAIProvider(
            provider_name="gemini",
            response_text="Think of gradient descent like walking downhill.",
        )
    )
    course_id, lesson_id = _create_course_and_lesson(client, instructor_headers)

    # Unenrolled student is blocked from using tutor on this lesson
    blocked = client.post(
        "/api/v1/ai/tutor",
        json={"question": "Why use gradient descent?", "lesson_id": lesson_id},
        headers=student_headers,
    )
    assert blocked.status_code == 403
    assert blocked.json()["error_code"] == "FORBIDDEN"

    # Enroll student -> tutor succeeds
    assert (
        client.post(
            "/api/v1/enrollments",
            json={"course_id": course_id},
            headers=student_headers,
        ).status_code
        == 201
    )
    allowed = client.post(
        "/api/v1/ai/tutor",
        json={"question": "Why use gradient descent?", "lesson_id": lesson_id},
        headers=student_headers,
    )
    assert allowed.status_code == 200
    assert allowed.json()["lesson_id"] == lesson_id
    assert "walking downhill" in allowed.json()["answer"]


def test_missing_api_key_returns_503_and_logs_error(
    client: TestClient,
    db_session: Session,
    set_ai_providers,
    student_user,
    student_headers: dict[str, str],
) -> None:
    set_ai_providers(
        gemini=MockAIProvider(provider_name="gemini", configured=False),
        groq=MockAIProvider(provider_name="groq", configured=False),
    )

    resp = client.post(
        "/api/v1/ai/tutor",
        json={"question": "What is Python?"},
        headers=student_headers,
    )
    assert resp.status_code == 503
    assert resp.json()["error_code"] == "AI_KEY_MISSING"

    logs = list(
        db_session.scalars(
            select(AIUsageLog).where(AIUsageLog.user_id == student_user.id)
        ).all()
    )
    assert len(logs) == 1
    assert logs[0].status == "error"
    assert logs[0].feature == "tutor"


def test_timeout_returns_504_and_logs_error(
    client: TestClient,
    db_session: Session,
    set_ai_providers,
    student_user,
    student_headers: dict[str, str],
) -> None:
    set_ai_providers(
        gemini=MockAIProvider(provider_name="gemini", configured=True, raise_timeout=True),
        groq=MockAIProvider(provider_name="groq", configured=False),
    )

    resp = client.post(
        "/api/v1/ai/tutor",
        json={"question": "Explain recursion."},
        headers=student_headers,
    )
    assert resp.status_code == 504
    assert resp.json()["error_code"] == "AI_TIMEOUT"

    logs = list(
        db_session.scalars(
            select(AIUsageLog).where(AIUsageLog.user_id == student_user.id)
        ).all()
    )
    assert len(logs) == 1
    assert logs[0].status == "error"


def test_invalid_json_returns_502(
    client: TestClient,
    set_ai_providers,
    student_headers: dict[str, str],
) -> None:
    set_ai_providers(
        gemini=MockAIProvider(
            provider_name="gemini",
            configured=True,
            return_invalid_json=True,
        ),
        groq=MockAIProvider(provider_name="groq", configured=False),
    )

    resp = client.post(
        "/api/v1/ai/summarize",
        json={"lesson_content": "Some valid lesson text to summarize."},
        headers=student_headers,
    )
    assert resp.status_code == 502
    assert resp.json()["error_code"] == "AI_INVALID_JSON"


def test_provider_fallback_only_when_backup_is_configured(
    client: TestClient,
    db_session: Session,
    set_ai_providers,
    student_user,
    student_headers: dict[str, str],
) -> None:
    # 1. Backup NOT configured -> does not fall back and returns primary error
    failing_primary = MockAIProvider(
        provider_name="gemini",
        configured=True,
        raise_provider_error=True,
    )
    unconfigured_backup = MockAIProvider(
        provider_name="groq",
        model_name="mock-groq-llama",
        configured=False,
        response_text="Backup answer",
    )
    set_ai_providers(gemini=failing_primary, groq=unconfigured_backup)

    no_fallback_resp = client.post(
        "/api/v1/ai/tutor",
        json={"question": "Hello tutor?"},
        headers=student_headers,
    )
    assert no_fallback_resp.status_code == 502
    assert no_fallback_resp.json()["error_code"] == "AI_PROVIDER_ERROR"
    assert len(failing_primary.calls) == 1
    assert len(unconfigured_backup.calls) == 0

    # 2. Backup IS configured -> falls back to groq and succeeds
    failing_primary_2 = MockAIProvider(
        provider_name="gemini",
        configured=True,
        raise_provider_error=True,
    )
    configured_backup = MockAIProvider(
        provider_name="groq",
        model_name="mock-groq-llama",
        configured=True,
        response_text="Fallback response from Groq.",
    )
    set_ai_providers(gemini=failing_primary_2, groq=configured_backup)

    fallback_resp = client.post(
        "/api/v1/ai/tutor",
        json={"question": "Hello tutor?"},
        headers=student_headers,
    )
    assert fallback_resp.status_code == 200
    data = fallback_resp.json()
    assert data["provider"] == "groq"
    assert data["model_name"] == "mock-groq-llama"
    assert data["answer"] == "Fallback response from Groq."
    assert len(failing_primary_2.calls) == 1
    assert len(configured_backup.calls) == 1

    logs = list(
        db_session.scalars(
            select(AIUsageLog)
            .where(AIUsageLog.user_id == student_user.id)
            .order_by(AIUsageLog.id.asc())
        ).all()
    )
    # 1 error from case 1 + 1 error (gemini) & 1 success (groq) from case 2
    assert [log.status for log in logs] == ["error", "error", "success"]

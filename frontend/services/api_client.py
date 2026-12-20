"""Central HTTP client for Streamlit -> FastAPI communication.

Streamlit NEVER accesses SQLite or SQLAlchemy directly; all data flows through this client.
"""

from __future__ import annotations

import os
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()

def get_backend_url() -> str:
    """Resolve BACKEND_URL dynamically from environment or Streamlit secrets."""
    env_url = os.getenv("BACKEND_URL")
    if env_url:
        return env_url.rstrip("/")
    try:
        import streamlit as st

        if "BACKEND_URL" in st.secrets:
            return str(st.secrets["BACKEND_URL"]).rstrip("/")
    except Exception:
        pass
    return "http://127.0.0.1:8000"


class APIError(Exception):
    """User-friendly error raised when a FastAPI request fails."""

    def __init__(self, message: str, status_code: int = 0) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class LMSAPIClient:
    """Thin typed HTTP client wrapping the LMS FastAPI backend."""

    def __init__(
        self,
        base_url: str | None = None,
        token: str | None = None,
        timeout: float = 35.0,
    ) -> None:
        self.base_url = (base_url or get_backend_url()).rstrip("/")
        self.api_base = f"{self.base_url}/api/v1"
        self.token = token
        self.timeout = timeout

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> Any:
        url = f"{self.api_base}{path}"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                response = client.request(
                    method=method,
                    url=url,
                    headers=self._headers(),
                    json=json_body,
                    params=params,
                )
        except httpx.TimeoutException as exc:
            raise APIError("Sunucu yanıt vermedi (zaman aşımı). Lütfen tekrar deneyin.", 504) from exc
        except httpx.RequestError as exc:
            raise APIError(
                f"Backend sunucusuna bağlanılamadı ({self.base_url}). FastAPI servisinin çalıştığından emin olun.",
                0,
            ) from exc

        if response.status_code == 204:
            return None

        try:
            payload = response.json()
        except ValueError:
            payload = None

        if response.status_code >= 400:
            detail = "Beklenmeyen bir hata oluştu."
            if isinstance(payload, dict):
                raw_detail = payload.get("detail")
                if isinstance(raw_detail, str):
                    detail = raw_detail
                elif isinstance(raw_detail, list) and raw_detail:
                    first = raw_detail[0]
                    if isinstance(first, dict):
                        detail = first.get("msg", detail)
            raise APIError(detail, response.status_code)

        return payload

    # --- Health ---
    def health(self) -> dict[str, Any]:
        return self._request("GET", "/health")

    # --- Auth ---
    def register(self, full_name: str, email: str, password: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/auth/register",
            json_body={"full_name": full_name, "email": email, "password": password},
        )

    def login(self, email: str, password: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/auth/login",
            json_body={"email": email, "password": password},
        )

    def me(self) -> dict[str, Any]:
        return self._request("GET", "/auth/me")

    def logout(self) -> dict[str, Any]:
        return self._request("POST", "/auth/logout")

    # --- Users ---
    def list_users(self, role: str | None = None) -> list[dict[str, Any]]:
        params = {"role": role} if role else None
        return self._request("GET", "/users", params=params)

    def update_my_profile(
        self,
        *,
        full_name: str | None = None,
        current_password: str | None = None,
        new_password: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {}
        if full_name is not None:
            body["full_name"] = full_name
        if current_password is not None:
            body["current_password"] = current_password
        if new_password is not None:
            body["new_password"] = new_password
        return self._request("PATCH", "/users/me", json_body=body)

    def admin_update_user(
        self,
        user_id: int,
        *,
        role: str | None = None,
        is_active: bool | None = None,
        full_name: str | None = None,
    ) -> dict[str, Any]:
        body: dict[str, Any] = {}
        if role is not None:
            body["role"] = role
        if is_active is not None:
            body["is_active"] = is_active
        if full_name is not None:
            body["full_name"] = full_name
        return self._request("PATCH", f"/users/{user_id}", json_body=body)

    # --- Courses ---
    def list_courses(
        self,
        *,
        q: str | None = None,
        category: str | None = None,
        level: str | None = None,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        params: dict[str, Any] = {}
        if q:
            params["q"] = q
        if category and category != "Tümü":
            params["category"] = category
        if level and level != "Tümü":
            params["level"] = level
        if status and status != "Tümü":
            params["status"] = status
        return self._request("GET", "/courses", params=params or None)

    def list_my_courses(self) -> list[dict[str, Any]]:
        return self._request("GET", "/courses/my")

    def get_course(self, course_id: int) -> dict[str, Any]:
        return self._request("GET", f"/courses/{course_id}")

    def create_course(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/courses", json_body=data)

    def update_course(self, course_id: int, data: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"/courses/{course_id}", json_body=data)

    def archive_course(self, course_id: int) -> dict[str, Any]:
        return self._request("DELETE", f"/courses/{course_id}")

    # --- Lessons ---
    def list_lessons(self, course_id: int) -> list[dict[str, Any]]:
        return self._request("GET", f"/courses/{course_id}/lessons")

    def create_lesson(self, course_id: int, data: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", f"/courses/{course_id}/lessons", json_body=data)

    def get_lesson(self, lesson_id: int) -> dict[str, Any]:
        return self._request("GET", f"/lessons/{lesson_id}")

    def update_lesson(self, lesson_id: int, data: dict[str, Any]) -> dict[str, Any]:
        return self._request("PATCH", f"/lessons/{lesson_id}", json_body=data)

    def delete_lesson(self, lesson_id: int) -> None:
        self._request("DELETE", f"/lessons/{lesson_id}")

    # --- Enrollments & Progress ---
    def enroll(self, course_id: int) -> dict[str, Any]:
        return self._request("POST", "/enrollments", json_body={"course_id": course_id})

    def my_enrollments(self) -> list[dict[str, Any]]:
        return self._request("GET", "/enrollments/me")

    def course_enrollments(self, course_id: int) -> list[dict[str, Any]]:
        return self._request("GET", f"/enrollments/course/{course_id}")

    def complete_lesson(self, lesson_id: int) -> dict[str, Any]:
        return self._request("POST", f"/progress/lessons/{lesson_id}/complete")

    def course_progress(self, course_id: int) -> dict[str, Any]:
        return self._request("GET", f"/progress/courses/{course_id}")

    def my_progress(self) -> dict[str, Any]:
        return self._request("GET", "/progress/me")

    # --- Quizzes ---
    def list_course_quizzes(self, course_id: int) -> list[dict[str, Any]]:
        return self._request("GET", f"/quizzes/course/{course_id}")

    def get_quiz(self, quiz_id: int) -> dict[str, Any]:
        return self._request("GET", f"/quizzes/{quiz_id}")

    def create_quiz(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/quizzes", json_body=data)

    def submit_quiz(self, quiz_id: int, answers: list[dict[str, int]]) -> dict[str, Any]:
        return self._request("POST", f"/quizzes/{quiz_id}/submit", json_body={"answers": answers})

    def quiz_results(self, quiz_id: int) -> list[dict[str, Any]]:
        return self._request("GET", f"/quizzes/{quiz_id}/results")

    def my_quiz_attempts(self) -> list[dict[str, Any]]:
        return self._request("GET", "/quizzes/my-attempts")

    # --- AI ---
    def ai_summarize(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/ai/summarize", json_body=data)

    def ai_generate_quiz(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/ai/generate-quiz", json_body=data)

    def ai_analyze_answer(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/ai/analyze-answer", json_body=data)

    def ai_tutor(self, data: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/ai/tutor", json_body=data)

    def ai_usage(self, limit: int = 100) -> list[dict[str, Any]]:
        return self._request("GET", "/ai/usage", params={"limit": limit})

    # --- Analytics ---
    def system_analytics(self) -> dict[str, Any]:
        return self._request("GET", "/analytics/system")

    def instructor_analytics(self) -> dict[str, Any]:
        return self._request("GET", "/analytics/instructor")

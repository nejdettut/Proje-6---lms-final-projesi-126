"""Tests for registration, JWT login, OAuth2 token form, logout revocation, and rate limiting."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.core.config import get_settings


def test_register_success_always_assigns_student_role(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "New Learner",
            "email": "New.Learner@Example.com",
            "password": "StrongPassword123!",
            "role": "admin",  # Must be ignored; public registration always assigns student
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "new.learner@example.com"
    assert data["full_name"] == "New Learner"
    assert data["role"] == "student"
    assert data["is_active"] is True
    assert "password_hash" not in data


def test_register_duplicate_email_rejected_with_409(client: TestClient) -> None:
    payload = {
        "full_name": "First User",
        "email": "duplicate@example.com",
        "password": "StrongPassword123!",
    }
    first = client.post("/api/v1/auth/register", json=payload)
    assert first.status_code == 201

    second = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Second User",
            "email": "DUPLICATE@example.com",
            "password": "AnotherPassword123!",
        },
    )
    assert second.status_code == 409
    assert second.json()["error_code"] == "CONFLICT"


def test_login_wrong_password_rejected_with_401(
    client: TestClient, student_user
) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"email": student_user.email, "password": "WrongPassword!"},
    )
    assert response.status_code == 401
    assert response.json()["error_code"] == "UNAUTHORIZED"


def test_valid_token_accepted_on_auth_me(
    client: TestClient, student_user, student_headers: dict[str, str]
) -> None:
    response = client.get("/api/v1/auth/me", headers=student_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == student_user.id
    assert data["email"] == student_user.email
    assert data["role"] == "student"


def test_invalid_token_rejected_with_401(client: TestClient) -> None:
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not.a.valid.jwt.token"},
    )
    assert response.status_code == 401
    assert response.json()["error_code"] == "UNAUTHORIZED"


def test_unauthenticated_access_to_protected_endpoint_rejected_with_401(
    client: TestClient,
) -> None:
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json()["error_code"] == "UNAUTHORIZED"


def test_logout_revokes_token_and_blocks_subsequent_requests(
    client: TestClient, student_headers: dict[str, str]
) -> None:
    before = client.get("/api/v1/auth/me", headers=student_headers)
    assert before.status_code == 200

    logout_resp = client.post("/api/v1/auth/logout", headers=student_headers)
    assert logout_resp.status_code == 200
    assert "logged out" in logout_resp.json()["message"].lower()

    after = client.get("/api/v1/auth/me", headers=student_headers)
    assert after.status_code == 401
    assert after.json()["error_code"] == "UNAUTHORIZED"


def test_oauth2_token_form_login_succeeds(
    client: TestClient, student_user
) -> None:
    response = client.post(
        "/api/v1/auth/token",
        data={"username": student_user.email, "password": "StrongPass123!"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["token_type"] == "bearer"
    assert isinstance(data["access_token"], str) and len(data["access_token"]) > 10
    assert data["user"]["email"] == student_user.email

    me_resp = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {data['access_token']}"},
    )
    assert me_resp.status_code == 200


def test_login_rate_limit_triggers_429(client: TestClient) -> None:
    client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Rate Limited User",
            "email": "ratelimit@example.com",
            "password": "StrongPassword123!",
        },
    )
    max_attempts = get_settings().login_rate_limit_max_attempts
    for _ in range(max_attempts):
        resp = client.post(
            "/api/v1/auth/login",
            json={"email": "ratelimit@example.com", "password": "WrongPassword!"},
        )
        assert resp.status_code == 401

    blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "ratelimit@example.com", "password": "StrongPassword123!"},
    )
    assert blocked.status_code == 429
    assert blocked.json()["error_code"] == "RATE_LIMITED"

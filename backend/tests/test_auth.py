"""Authentication tests: registration restrictions, login, JWT validation."""

import pytest
from backend.app.models.user import User


def test_auth_me_without_token(client):
    """GET /api/auth/me without authorization header should return 401."""
    res = client.get("/api/auth/me")
    assert res.status_code == 401


def test_auth_me_with_valid_token(client, auth_headers, test_admin_user):
    """GET /api/auth/me with valid Bearer token returns user profile."""
    res = client.get("/api/auth/me", headers=auth_headers)
    assert res.status_code == 200
    data = res.json()
    assert data["email"] == test_admin_user.email
    assert data["role"] == "hr_admin"


def test_login_success(client, test_admin_user):
    """POST /api/auth/login with valid credentials returns JWT."""
    res = client.post(
        "/api/auth/login",
        json={"email": "hr_admin@company.com", "password": "SecurePassword123!"},
    )
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == "hr_admin@company.com"


def test_login_failure_wrong_password(client, test_admin_user):
    """POST /api/auth/login with invalid password returns 401."""
    res = client.post(
        "/api/auth/login",
        json={"email": "hr_admin@company.com", "password": "WrongPassword!"},
    )
    assert res.status_code == 401
    assert "Incorrect email or password" in res.json()["detail"]


def test_register_blocked_when_user_exists(client, test_admin_user):
    """POST /api/auth/register must reject registration if an admin user already exists."""
    res = client.post(
        "/api/auth/register",
        json={"email": "another_admin@company.com", "password": "Password1234!"},
    )
    assert res.status_code == 400
    assert "Registration is disabled" in res.json()["detail"]

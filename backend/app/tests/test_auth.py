from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient

from app.core.config import settings
from app.tests.conftest import audit_actions


def test_health(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["db"] == "ok"
    assert body["model"] == "digit-cnn-v1"
    assert "X-Correlation-ID" in response.headers


def test_login_success_sets_cookie_and_returns_user(client: TestClient):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "student1@college.edu", "password": "Student@12345"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["role"] == "student"
    assert body["user"]["student_roll_no"] == "1BCS003"
    assert body["expires_in"] == settings.access_token_minutes * 60
    assert "refresh_token" in client.cookies


def test_login_failure_is_audited(client: TestClient, db_session):
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "student1@college.edu", "password": "WrongPassword@1"},
    )
    assert response.status_code == 401
    assert response.json()["error_code"] == "UNAUTHENTICATED"
    assert audit_actions(db_session, "USER_LOGIN_FAILED") == 1


def test_me_requires_access_token(client: TestClient):
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json()["error_code"] == "UNAUTHENTICATED"


def test_me_with_access_token(client: TestClient):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "teacher1@college.edu", "password": "Teacher@12345"},
    ).json()
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {login['access_token']}"},
    )
    assert response.status_code == 200
    assert response.json()["role"] == "teacher"
    assert response.json()["teacher_employee_code"] == "T001"


def test_refresh_rotates_token(client: TestClient):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "student1@college.edu", "password": "Student@12345"},
    ).json()
    old_refresh = login["refresh_token"]
    response = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert response.status_code == 200
    new_refresh = response.json()["refresh_token"]
    assert new_refresh != old_refresh

    replay = client.post("/api/v1/auth/refresh", json={"refresh_token": old_refresh})
    assert replay.status_code == 401


def test_forged_jwt_is_rejected(client: TestClient):
    now = int(datetime.now(timezone.utc).timestamp())
    forged = jwt.encode(
        {
            "sub": "1",
            "role": "admin",
            "type": "access",
            "iat": now,
            "exp": now + 900,
            "iss": settings.jwt_issuer,
            "aud": settings.jwt_audience,
            "jti": "forged",
        },
        "forged-secret-key-for-negative-test-123456",
        algorithm=settings.jwt_algorithm,
    )
    response = client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {forged}"}
    )
    assert response.status_code == 401

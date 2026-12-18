import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings, settings
from app.core.errors import DomainError, ErrorCode
from app.core.rate_limit import (
    check_login_lockout,
    clear_login_failures,
    record_login_failure,
)
from app.tests.conftest import audit_actions

STRONG_JWT = "prod-jwt-key-9f3a2b7c4d8e1f6a0b5c2d9e7a4f1c8d"
STRONG_QR = "prod-qr-key-6d9c4f2a8b1e7d3c5a0f9b2e4c7d1a6f"


class FakeRedis:
    """Minimal in-memory stand-in; no real Redis server required."""

    def __init__(self) -> None:
        self.values: dict[str, int] = {}
        self.ttls: dict[str, int] = {}

    def incr(self, key: str) -> int:
        self.values[key] = self.values.get(key, 0) + 1
        return self.values[key]

    def expire(self, key: str, ttl: int) -> bool:
        self.ttls[key] = int(ttl)
        return True

    def get(self, key: str) -> bytes | None:
        value = self.values.get(key)
        return None if value is None else str(value).encode("ascii")

    def delete(self, key: str) -> int:
        self.values.pop(key, None)
        self.ttls.pop(key, None)
        return 1


def _fake_redis(monkeypatch) -> FakeRedis:
    fake = FakeRedis()
    monkeypatch.setattr("app.core.rate_limit.get_redis", lambda: fake)
    return fake


def test_strong_secrets_required_outside_local_and_test() -> None:
    with pytest.raises(ValidationError):
        Settings(app_env="production", jwt_secret="too-short", qr_signing_secret=STRONG_QR)
    with pytest.raises(ValidationError):
        Settings(app_env="production", jwt_secret=STRONG_JWT, qr_signing_secret="short")
    with pytest.raises(ValidationError):
        Settings(
            app_env="production",
            jwt_secret="local-dev-only-change-this-secret-padded-to-length",
            qr_signing_secret=STRONG_QR,
        )

    configured = Settings(
        app_env="production",
        jwt_secret=STRONG_JWT,
        qr_signing_secret=STRONG_QR,
    )
    assert len(configured.jwt_secret) >= 32
    assert len(configured.qr_signing_secret) >= 32


def test_non_local_env_is_strict_even_when_not_named_production() -> None:
    with pytest.raises(ValidationError):
        Settings(app_env="staging", jwt_secret="short", qr_signing_secret=STRONG_QR)


def test_local_env_keeps_current_test_friendly_defaults() -> None:
    configured = Settings(
        app_env="test",
        jwt_secret="short-local-value",
        qr_signing_secret="short-local-value",
        cors_origins="*",
    )
    assert configured.is_local_or_test
    assert configured.cors_origin_list == ["*"]


def test_strict_cors_rejects_wildcard_and_trailing_slash_in_production() -> None:
    with pytest.raises(ValidationError):
        Settings(
            app_env="production",
            jwt_secret=STRONG_JWT,
            qr_signing_secret=STRONG_QR,
            cors_origins="*",
        )
    with pytest.raises(ValidationError):
        Settings(
            app_env="production",
            jwt_secret=STRONG_JWT,
            qr_signing_secret=STRONG_QR,
            cors_origins="https://example.com/",
        )
    with pytest.raises(ValidationError):
        Settings(
            app_env="production",
            jwt_secret=STRONG_JWT,
            qr_signing_secret=STRONG_QR,
            cors_origins="ftp://example.com",
        )

    configured = Settings(
        app_env="production",
        jwt_secret=STRONG_JWT,
        qr_signing_secret=STRONG_QR,
        cors_origins="https://app.example.com, http://localhost:5173",
    )
    assert configured.cors_origin_list == ["https://app.example.com", "http://localhost:5173"]


def test_lockout_tracks_both_keys_expires_and_clears(monkeypatch) -> None:
    fake = _fake_redis(monkeypatch)
    email = "locked@college.edu"
    ip_address = "203.0.113.7"
    email_key = f"auth:fail:email:{email}"
    ip_key = f"auth:fail:ip:{ip_address}"

    for _ in range(settings.login_lockout_max_failures):
        record_login_failure(email=email, ip_address=ip_address)

    assert fake.values[email_key] == settings.login_lockout_max_failures
    assert fake.values[ip_key] == settings.login_lockout_max_failures
    expected_ttl = settings.login_lockout_minutes * 60
    assert fake.ttls[email_key] == expected_ttl
    assert fake.ttls[ip_key] == expected_ttl

    with pytest.raises(DomainError) as denied:
        check_login_lockout(email=email, ip_address=ip_address)
    assert denied.value.code == ErrorCode.RATE_LIMITED
    assert "email" in denied.value.details["scopes"]
    assert "ip" in denied.value.details["scopes"]

    clear_login_failures(email=email, ip_address=ip_address)
    assert email_key not in fake.values
    assert ip_key not in fake.values
    check_login_lockout(email=email, ip_address=ip_address)


def test_login_endpoint_locks_after_repeated_failures(
    client: TestClient, monkeypatch, db_session
) -> None:
    _fake_redis(monkeypatch)
    payload = {"email": "student1@college.edu", "password": "WrongPassword@1"}
    for _ in range(settings.login_lockout_max_failures):
        response = client.post("/api/v1/auth/login", json=payload)
        assert response.status_code == 401

    denied = client.post(
        "/api/v1/auth/login",
        json={"email": payload["email"], "password": "Student@12345"},
    )
    assert denied.status_code == 429
    assert denied.json()["error_code"] == "RATE_LIMITED"
    assert "failed login" in denied.json()["message"].lower()
    assert audit_actions(db_session, "USER_LOGIN_LOCKED") == 1


def test_successful_login_clears_failure_counter(client: TestClient, monkeypatch) -> None:
    fake = _fake_redis(monkeypatch)
    email = "student1@college.edu"
    client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "WrongPassword@1"},
    )
    assert f"auth:fail:email:{email}" in fake.values

    response = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Student@12345"},
    )
    assert response.status_code == 200
    assert f"auth:fail:email:{email}" not in fake.values

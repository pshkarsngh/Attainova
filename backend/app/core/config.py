from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]

_LENIENT_ENVS = {"local", "test"}

# Exact values that must never be accepted as real secrets.
_WEAK_SECRET_VALUES = {
    "secret",
    "password",
    "changeme",
    "change-me",
    "admin",
    "jwtsecret",
    "jwt_secret",
    "qrsecret",
    "qr_signing_secret",
}

# Obvious placeholder markers. Kept narrow so legitimate secrets containing
# words like "secret" are not rejected.
_WEAK_SECRET_MARKERS = (
    "replace-with",
    "replace_with",
    "change-this",
    "change_this",
    "changeme",
    "placeholder",
    "your-secret",
    "your_secret",
    "dev-only",
    "local-dev",
    "insecure",
    "weak-secret",
    "default-secret",
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: str = "local"
    debug: bool = True
    database_url: str = "sqlite:///./data/app.db"

    jwt_secret: str = "local-dev-only-change-this-secret"
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = 15
    refresh_token_days: int = 7
    jwt_issuer: str = "marks-attainment-api"
    jwt_audience: str = "marks-attainment-web"

    qr_signing_secret: str = "local-qr-dev-only-change-this-secret"
    qr_ttl_minutes: int = 1440

    upload_dir: str = "storage/uploads"
    export_dir: str = "storage/exports"
    max_upload_mb: int = 10

    ocr_min_box_confidence: float = 0.90
    ocr_min_question_confidence: float = 0.85
    ocr_model_path: str = "models/active"

    report_template_path: str = "assets/1BCS302-OOPJ.xlsx"
    cors_origins: str = "http://localhost:5173"

    redis_url: str = "redis://localhost:6379/0"
    queue_name: str = "default"
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_timeout: int = 30

    # Redis-backed login lockout. A successful login clears the counters, and
    # every counter carries a TTL so accounts are never locked permanently.
    login_lockout_max_failures: int = 5
    login_lockout_minutes: int = 15

    app_version: str = "0.1.0"

    @field_validator("login_lockout_max_failures", "login_lockout_minutes")
    @classmethod
    def positive_lockout_values(cls, value: int) -> int:
        if value < 1:
            raise ValueError("Login lockout settings must be positive integers")
        return value

    @model_validator(mode="after")
    def validate_deployment_settings(self) -> "Settings":
        """Fail startup for weak secrets or loose CORS outside local/test."""
        if self.is_local_or_test:
            return self
        self._validate_strong_secret("jwt_secret", self.jwt_secret)
        self._validate_strong_secret("qr_signing_secret", self.qr_signing_secret)
        self._validate_strict_cors(self.cors_origins)
        return self

    @staticmethod
    def _validate_strong_secret(field_name: str, value: str) -> None:
        stripped = value.strip()
        if len(stripped) < 32:
            raise ValueError(f"{field_name} must be at least 32 characters in non-local environments")
        if value != stripped:
            raise ValueError(f"{field_name} must not have leading or trailing whitespace")
        normalized = stripped.lower()
        if normalized in _WEAK_SECRET_VALUES or any(
            marker in normalized for marker in _WEAK_SECRET_MARKERS
        ):
            raise ValueError(f"{field_name} is a placeholder or known weak secret")

    @staticmethod
    def _validate_strict_cors(value: str) -> None:
        origins = [origin.strip() for origin in value.split(",") if origin.strip()]
        if not origins:
            raise ValueError("cors_origins must contain at least one origin in non-local environments")
        for origin in origins:
            if "*" in origin:
                raise ValueError("cors_origins must not contain wildcards in non-local environments")
            if origin.endswith("/"):
                raise ValueError("cors_origins entries must not have a trailing slash")
            parsed = urlparse(origin)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                raise ValueError("cors_origins entries must be http(s) origins")
            if parsed.path or parsed.query or parsed.fragment or parsed.username or parsed.password:
                raise ValueError("cors_origins entries must be bare origins (scheme://host[:port])")
            try:
                parsed.port
            except ValueError as exc:
                raise ValueError("cors_origins contains an invalid port") from exc

    @property
    def is_local_or_test(self) -> bool:
        return self.app_env.strip().lower() in _LENIENT_ENVS

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

from __future__ import annotations

from collections.abc import Callable
from typing import Any, TypeVar

from fastapi import Request

from app.core.config import settings
from app.core.errors import DomainError, ErrorCode
from app.core.logging import log_event
from app.core.queue import get_redis

T = TypeVar("T")


def _handle_redis_failure(action: str, exc: Exception) -> None:
    """Fail open only for local/test; security controls fail closed elsewhere."""
    log_event("AUTH_REDIS_UNAVAILABLE", action=action, error=type(exc).__name__)
    if settings.is_local_or_test:
        return
    raise DomainError(
        ErrorCode.RATE_LIMITED,
        "Authentication security service is unavailable.",
        details={"action": action},
    ) from exc


def _redis_call(action: str, operation: Callable[[Any], T]) -> T | None:
    try:
        return operation(get_redis())
    except DomainError:
        raise
    except Exception as exc:
        _handle_redis_failure(action, exc)
        return None


def enforce_rate_limit(
    *,
    request: Request,
    scope: str,
    limit: int,
    window_seconds: int,
    subject: str | None = None,
) -> None:
    """Fixed-window rate limit backed by Redis.

    ``INCR`` is atomic, so this is safe with many concurrent workers sharing one
    Redis instance. Fails open in local/test if Redis is unavailable; fails
    closed otherwise.
    """
    client_ip = request.client.host if request.client else "unknown"
    key = f"rl:{scope}:{subject or client_ip}"

    def operation(redis: Any) -> None:
        current = int(redis.incr(key))
        if current == 1:
            redis.expire(key, window_seconds)
        if current > limit:
            raise DomainError(ErrorCode.RATE_LIMITED)

    _redis_call("rate_limit", operation)


def _failure_keys(email: str, ip_address: str | None) -> tuple[str, str]:
    normalized_email = email.strip().lower()
    normalized_ip = (ip_address or "unknown").strip() or "unknown"
    return (
        f"auth:fail:email:{normalized_email}",
        f"auth:fail:ip:{normalized_ip}",
    )


def _failure_count(redis: Any, key: str) -> int:
    raw = redis.get(key)
    if raw is None:
        return 0
    try:
        return max(0, int(raw))
    except (TypeError, ValueError):
        return 0


def check_login_lockout(*, email: str, ip_address: str | None) -> None:
    """Reject logins once either the email or IP failure counter is saturated."""
    threshold = settings.login_lockout_max_failures

    def operation(redis: Any) -> None:
        exceeded = [
            scope
            for scope, key in zip(("email", "ip"), _failure_keys(email, ip_address))
            if _failure_count(redis, key) >= threshold
        ]
        if exceeded:
            raise DomainError(
                ErrorCode.RATE_LIMITED,
                "Too many failed login attempts. Please try again later.",
                details={
                    "scopes": exceeded,
                    "threshold": threshold,
                    "retry_after_seconds": settings.login_lockout_minutes * 60,
                },
            )

    _redis_call("login_lockout_check", operation)


def record_login_failure(*, email: str, ip_address: str | None) -> None:
    """Increment both failure counters and apply a bounded lockout TTL."""
    threshold = settings.login_lockout_max_failures
    ttl_seconds = settings.login_lockout_minutes * 60

    def operation(redis: Any) -> None:
        for key in _failure_keys(email, ip_address):
            count = int(redis.incr(key))
            # Set a TTL on first use and refresh it once the threshold is hit so
            # a saturated counter always expires instead of locking forever.
            if count == 1 or count >= threshold:
                redis.expire(key, ttl_seconds)

    _redis_call("login_failure_record", operation)


def clear_login_failures(*, email: str, ip_address: str | None) -> None:
    """Clear failure counters after a successful authentication."""

    def operation(redis: Any) -> None:
        for key in _failure_keys(email, ip_address):
            redis.delete(key)

    _redis_call("login_failure_clear", operation)

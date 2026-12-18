import base64
import hashlib
import hmac
import json
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.config import settings
from app.core.errors import DomainError, ErrorCode

_password_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=2,
    hash_len=32,
    salt_len=16,
)


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def create_access_token(user_id: int, role: str) -> str:
    return _create_token(
        user_id=user_id,
        role=role,
        token_type="access",
        lifetime=timedelta(minutes=settings.access_token_minutes),
    )


def create_refresh_token(user_id: int, role: str) -> tuple[str, str]:
    """Return (token, jti). The jti is stored for rotation and revocation."""
    jti = uuid.uuid4().hex
    token = _create_token(
        user_id=user_id,
        role=role,
        token_type="refresh",
        lifetime=timedelta(days=settings.refresh_token_days),
        jti=jti,
    )
    return token, jti


def _create_token(
    *,
    user_id: int,
    role: str,
    token_type: str,
    lifetime: timedelta,
    jti: str | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role,
        "type": token_type,
        "iat": int(now.timestamp()),
        "exp": int((now + lifetime).timestamp()),
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "jti": jti or uuid.uuid4().hex,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_token(token: str, expected_type: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
            audience=settings.jwt_audience,
            issuer=settings.jwt_issuer,
            options={"require": ["exp", "iat", "sub", "jti", "type"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise DomainError(ErrorCode.TOKEN_EXPIRED) from exc
    except jwt.PyJWTError as exc:
        raise DomainError(ErrorCode.UNAUTHENTICATED) from exc
    if payload.get("type") != expected_type:
        raise DomainError(ErrorCode.UNAUTHENTICATED)
    return payload


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_qr_token(
    *,
    student_id: int,
    exam_id: int,
    template_version_id: int,
    nonce: str | None = None,
    ttl_minutes: int | None = None,
) -> str:
    now = int(datetime.now(timezone.utc).timestamp())
    payload = {
        "v": 1,
        "sid": student_id,
        "eid": exam_id,
        "tid": template_version_id,
        "n": nonce or uuid.uuid4().hex,
        "iat": now,
        "exp": now + (ttl_minutes or settings.qr_ttl_minutes) * 60,
    }
    return sign_qr_payload(payload)


def sign_qr_payload(payload: dict[str, Any], secret: str | None = None) -> str:
    secret_value = secret or settings.qr_signing_secret
    payload_json = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    payload_b64 = _b64url_encode(payload_json)
    signing_input = f"v1.{payload_b64}"
    signature = hmac.new(secret_value.encode("utf-8"), signing_input.encode("ascii"), hashlib.sha256).digest()
    return f"{signing_input}.{_b64url_encode(signature)}"


def decode_and_verify_qr(token: str) -> dict[str, Any]:
    parts = token.split(".")
    if len(parts) != 3 or parts[0] != "v1":
        raise DomainError(ErrorCode.QR_INVALID_SIGNATURE)
    signing_input = f"{parts[0]}.{parts[1]}"
    signature = _b64url_decode(parts[2])
    expected = hmac.new(
        settings.qr_signing_secret.encode("utf-8"),
        signing_input.encode("ascii"),
        hashlib.sha256,
    ).digest()
    if not hmac.compare_digest(signature, expected):
        raise DomainError(ErrorCode.QR_INVALID_SIGNATURE)
    try:
        payload = json.loads(_b64url_decode(parts[1]))
    except (ValueError, UnicodeDecodeError) as exc:
        raise DomainError(ErrorCode.QR_INVALID_SIGNATURE) from exc
    expiry = payload.get("exp")
    if not isinstance(expiry, int) or datetime.now(timezone.utc).timestamp() > expiry + 60:
        raise DomainError(ErrorCode.QR_EXPIRED)
    return payload

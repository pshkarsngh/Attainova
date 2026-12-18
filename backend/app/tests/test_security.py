from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app.core.deps import CurrentUser, require_roles
from app.core.errors import DomainError, ErrorCode
from app.core.security import create_qr_token, decode_and_verify_qr, sign_qr_payload
from app.models import Submission


def test_qr_token_round_trip():
    token = create_qr_token(student_id=1, exam_id=1, template_version_id=1)
    payload = decode_and_verify_qr(token)
    assert payload["sid"] == 1
    assert payload["eid"] == 1
    assert payload["tid"] == 1
    assert payload["exp"] > payload["iat"]


def test_tampered_qr_is_rejected():
    payload = {
        "v": 1,
        "sid": 1,
        "eid": 1,
        "tid": 1,
        "n": "nonce",
        "iat": int(datetime.now(timezone.utc).timestamp()),
        "exp": int((datetime.now(timezone.utc) + timedelta(minutes=10)).timestamp()),
    }
    token = sign_qr_payload(payload, secret="attacker-secret")
    with pytest.raises(DomainError) as exc_info:
        decode_and_verify_qr(token)
    assert exc_info.value.code == ErrorCode.QR_INVALID_SIGNATURE


def test_expired_qr_is_rejected():
    token = create_qr_token(
        student_id=1,
        exam_id=1,
        template_version_id=1,
        ttl_minutes=-10,
    )
    with pytest.raises(DomainError) as exc_info:
        decode_and_verify_qr(token)
    assert exc_info.value.code == ErrorCode.QR_EXPIRED


def test_role_dependency_blocks_student():
    dependency = require_roles("admin", "teacher")
    student = CurrentUser(id=1, email="s@test.local", full_name="S", role="student")
    with pytest.raises(DomainError) as exc_info:
        dependency(student)
    assert exc_info.value.code == ErrorCode.FORBIDDEN_ROLE


def test_only_one_accepted_submission_per_student_exam(db_session):
    now = datetime.now(timezone.utc)
    first = Submission(
        student_id=1,
        exam_id=1,
        image_path="storage/uploads/a.jpg",
        image_hash="hash-a",
        mime_type="image/jpeg",
        status="accepted",
        created_at=now,
        updated_at=now,
    )
    db_session.add(first)
    db_session.commit()

    duplicate = Submission(
        student_id=1,
        exam_id=1,
        image_path="storage/uploads/b.jpg",
        image_hash="hash-b",
        mime_type="image/jpeg",
        status="accepted",
        created_at=now,
        updated_at=now,
    )
    db_session.add(duplicate)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

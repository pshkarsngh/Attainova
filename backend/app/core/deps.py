from dataclasses import dataclass
from typing import Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.errors import DomainError, ErrorCode
from app.core.security import decode_token
from app.db.session import SessionLocal
from app.models.identity import User

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class CurrentUser:
    id: int
    email: str
    full_name: str
    role: str


def get_db():
    with SessionLocal() as session:
        yield session


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> CurrentUser:
    if credentials is None or not credentials.credentials:
        raise DomainError(ErrorCode.UNAUTHENTICATED)
    payload = decode_token(credentials.credentials, expected_type="access")
    try:
        user_id = int(payload["sub"])
    except (KeyError, TypeError, ValueError) as exc:
        raise DomainError(ErrorCode.UNAUTHENTICATED) from exc
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise DomainError(ErrorCode.UNAUTHENTICATED)
    return CurrentUser(id=user.id, email=user.email, full_name=user.full_name, role=user.role)


def require_roles(*allowed_roles: str) -> Callable[..., CurrentUser]:
    def dependency(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.role not in allowed_roles:
            raise DomainError(ErrorCode.FORBIDDEN_ROLE)
        return user

    return dependency


def admin_only(user: CurrentUser = Depends(require_roles("admin"))) -> CurrentUser:
    return user


def teacher_or_admin(user: CurrentUser = Depends(require_roles("teacher", "admin"))) -> CurrentUser:
    return user


def student_only(user: CurrentUser = Depends(require_roles("student"))) -> CurrentUser:
    return user


def http_exception_from_domain(error: DomainError) -> HTTPException:
    return HTTPException(status_code=error.status_code, detail=error.message)

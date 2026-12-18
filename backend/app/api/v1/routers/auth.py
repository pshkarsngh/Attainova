from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import get_current_user, get_db
from app.core.errors import DomainError, ErrorCode
from app.core.rate_limit import check_login_lockout, enforce_rate_limit
from app.schemas.auth import LoginRequest, LogoutRequest, RefreshRequest, TokenResponse, UserSummary
from app.services.audit import AuditService
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])

COOKIE_NAME = "refresh_token"


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.app_env.lower() not in {"local", "test"},
        max_age=settings.refresh_token_days * 24 * 60 * 60,
        path="/",
    )


def _audit_denial(
    db: Session,
    *,
    action: str,
    ip_address: str | None,
    user_agent: str | None,
    details: dict,
) -> None:
    AuditService(db).log(
        action=action,
        details=details,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.commit()


def _enforce_login_lockout(
    db: Session,
    *,
    email: str,
    ip_address: str | None,
    user_agent: str | None,
) -> None:
    try:
        check_login_lockout(email=email, ip_address=ip_address)
    except DomainError as exc:
        _audit_denial(
            db,
            action="USER_LOGIN_LOCKED",
            ip_address=ip_address,
            user_agent=user_agent,
            details={"email": email, "reason": exc.message, **exc.details},
        )
        raise


def _enforce_limited(
    db: Session,
    *,
    request: Request,
    scope: str,
    limit: int,
    window_seconds: int,
    subject: str | None = None,
) -> None:
    try:
        enforce_rate_limit(
            request=request,
            scope=scope,
            limit=limit,
            window_seconds=window_seconds,
            subject=subject,
        )
    except DomainError as exc:
        if exc.code == ErrorCode.RATE_LIMITED:
            _audit_denial(
                db,
                action="AUTH_RATE_LIMITED",
                ip_address=request.client.host if request.client else None,
                user_agent=request.headers.get("user-agent"),
                details={
                    "scope": scope,
                    "limit": limit,
                    "window_seconds": window_seconds,
                    "reason": exc.message,
                },
            )
        raise


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    normalized_email = payload.email.strip().lower()
    client_ip = _client_ip(request)
    user_agent = request.headers.get("user-agent")

    _enforce_login_lockout(
        db,
        email=normalized_email,
        ip_address=client_ip,
        user_agent=user_agent,
    )
    _enforce_limited(
        db,
        request=request,
        scope="login:ip",
        limit=10,
        window_seconds=60,
    )
    _enforce_limited(
        db,
        request=request,
        scope="login:email",
        limit=5,
        window_seconds=60,
        subject=normalized_email,
    )
    result = AuthService(db).login(
        email=payload.email,
        password=payload.password,
        ip_address=client_ip,
        user_agent=user_agent,
    )
    _set_refresh_cookie(response, result.refresh_token)
    return result


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    payload: RefreshRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    _enforce_limited(
        db,
        request=request,
        scope="refresh:ip",
        limit=30,
        window_seconds=60,
    )
    token = payload.refresh_token or request.cookies.get(COOKIE_NAME)
    if not token:
        raise DomainError(ErrorCode.UNAUTHENTICATED, "Refresh token is required.")
    result = AuthService(db).refresh(
        refresh_token=token,
        ip_address=_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    _set_refresh_cookie(response, result.refresh_token)
    return result


@router.post("/logout")
def logout(
    payload: LogoutRequest | None,
    request: Request,
    response: Response,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    token = (payload.refresh_token if payload else None) or request.cookies.get(COOKIE_NAME)
    if not token:
        raise DomainError(ErrorCode.UNAUTHENTICATED, "Refresh token is required.")
    AuthService(db).logout(
        refresh_token=token,
        actor=current_user,
        ip_address=_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"status": "ok"}


@router.get("/me", response_model=UserSummary)
def me(current_user=Depends(get_current_user), db: Session = Depends(get_db)) -> UserSummary:
    return AuthService(db).me(current_user.id)

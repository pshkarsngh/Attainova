from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import CurrentUser
from app.core.errors import DomainError, ErrorCode
from app.core.rate_limit import check_login_lockout, clear_login_failures, record_login_failure
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_token,
    verify_password,
)
from app.repositories.auth import RefreshTokenRepository, UserRepository
from app.schemas.auth import TokenResponse, UserSummary
from app.services.audit import AuditService


def _as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserRepository(db)
        self.refresh_tokens = RefreshTokenRepository(db)
        self.audit = AuditService(db)

    def login(
        self,
        *,
        email: str,
        password: str,
        ip_address: str | None,
        user_agent: str | None,
    ) -> TokenResponse:
        normalized_email = email.strip().lower()
        self._enforce_login_lockout(normalized_email, ip_address, user_agent)

        user = self.users.get_by_email(normalized_email)
        valid = user is not None and verify_password(password, user.password_hash)
        if user is None or not valid or not user.is_active:
            self._record_failed_login(normalized_email, ip_address, user_agent)
            self.audit.log(
                action="USER_LOGIN_FAILED",
                details={"email": normalized_email},
                ip_address=ip_address,
                user_agent=user_agent,
            )
            self.db.commit()
            raise DomainError(ErrorCode.UNAUTHENTICATED, "Invalid email or password.")

        self._clear_login_failures(normalized_email, ip_address, user_agent)

        access_token = create_access_token(user.id, user.role)
        refresh_token, jti = create_refresh_token(user.id, user.role)
        expires_at = datetime.now(timezone.utc) + timedelta(days=settings.refresh_token_days)
        self.refresh_tokens.create(
            user_id=user.id,
            jti=jti,
            token=refresh_token,
            expires_at=expires_at,
        )
        self.users.touch_last_login(user, datetime.now(timezone.utc))
        self.audit.log(
            action="USER_LOGIN",
            actor_id=user.id,
            actor_role=user.role,
            entity_type="users",
            entity_id=user.id,
            details={"method": "email_password"},
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.commit()
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.access_token_minutes * 60,
            user=self._summary(user),
        )

    def refresh(
        self,
        *,
        refresh_token: str,
        ip_address: str | None,
        user_agent: str | None,
    ) -> TokenResponse:
        payload = decode_token(refresh_token, expected_type="refresh")
        jti = payload["jti"]
        stored = self.refresh_tokens.get_by_jti(jti)
        now = datetime.now(timezone.utc)
        if (
            stored is None
            or stored.is_revoked
            or stored.token_hash != hash_token(refresh_token)
            or _as_utc(stored.expires_at) < now
        ):
            self.audit.log(
                action="TOKEN_REFRESH_FAILED",
                details={"reason": "invalid_or_revoked"},
                ip_address=ip_address,
                user_agent=user_agent,
            )
            self.db.commit()
            raise DomainError(ErrorCode.UNAUTHENTICATED, "Refresh token is invalid.")

        user = self.users.get_by_id(stored.user_id)
        if user is None or not user.is_active:
            raise DomainError(ErrorCode.UNAUTHENTICATED)

        stored.is_revoked = True
        self.db.add(stored)
        access_token = create_access_token(user.id, user.role)
        new_refresh_token, new_jti = create_refresh_token(user.id, user.role)
        self.refresh_tokens.create(
            user_id=user.id,
            jti=new_jti,
            token=new_refresh_token,
            expires_at=now + timedelta(days=settings.refresh_token_days),
        )
        self.audit.log(
            action="TOKEN_REFRESH",
            actor_id=user.id,
            actor_role=user.role,
            entity_type="users",
            entity_id=user.id,
            details={"rotated": True},
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.commit()
        return TokenResponse(
            access_token=access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
            expires_in=settings.access_token_minutes * 60,
            user=self._summary(user),
        )

    def logout(
        self,
        *,
        refresh_token: str,
        actor: CurrentUser,
        ip_address: str | None,
        user_agent: str | None,
    ) -> None:
        payload = decode_token(refresh_token, expected_type="refresh")
        stored = self.refresh_tokens.get_by_jti(payload["jti"])
        if stored is not None and stored.user_id == actor.id:
            stored.is_revoked = True
            self.db.add(stored)
        self.audit.log(
            action="LOGOUT",
            actor_id=actor.id,
            actor_role=actor.role,
            entity_type="users",
            entity_id=actor.id,
            details={"revoked": stored is not None},
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.db.commit()

    def me(self, user_id: int) -> UserSummary:
        user = self.users.get_by_id(user_id)
        if user is None or not user.is_active:
            raise DomainError(ErrorCode.UNAUTHENTICATED)
        return self._summary(user)

    def _enforce_login_lockout(
        self,
        normalized_email: str,
        ip_address: str | None,
        user_agent: str | None,
    ) -> None:
        try:
            check_login_lockout(email=normalized_email, ip_address=ip_address)
        except DomainError as exc:
            self.audit.log(
                action="USER_LOGIN_LOCKED",
                details={"email": normalized_email, "reason": exc.message, **exc.details},
                ip_address=ip_address,
                user_agent=user_agent,
            )
            self.db.commit()
            raise

    def _record_failed_login(
        self,
        normalized_email: str,
        ip_address: str | None,
        user_agent: str | None,
    ) -> None:
        try:
            record_login_failure(email=normalized_email, ip_address=ip_address)
        except DomainError as exc:
            self.audit.log(
                action="AUTH_FAILURE_TRACKING_UNAVAILABLE",
                details={"email": normalized_email, "reason": exc.message},
                ip_address=ip_address,
                user_agent=user_agent,
            )
            self.db.commit()
            raise

    def _clear_login_failures(
        self,
        normalized_email: str,
        ip_address: str | None,
        user_agent: str | None,
    ) -> None:
        try:
            clear_login_failures(email=normalized_email, ip_address=ip_address)
        except DomainError as exc:
            self.audit.log(
                action="AUTH_FAILURE_CLEAR_UNAVAILABLE",
                details={"email": normalized_email, "reason": exc.message},
                ip_address=ip_address,
                user_agent=user_agent,
            )
            self.db.commit()
            raise

    @staticmethod
    def _summary(user) -> UserSummary:
        roll_no = user.student_profile.roll_no if user.student_profile else None
        employee_code = user.teacher_profile.employee_code if user.teacher_profile else None
        return UserSummary(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            student_roll_no=roll_no,
            teacher_employee_code=employee_code,
        )

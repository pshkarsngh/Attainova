from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password, hash_token
from app.models.identity import RefreshToken, User


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email))

    def get_by_id(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def create(
        self,
        *,
        email: str,
        full_name: str,
        password: str,
        role: str,
    ) -> User:
        user = User(
            email=email.strip().lower(),
            full_name=full_name,
            password_hash=hash_password(password),
            role=role,
            is_active=True,
        )
        self.db.add(user)
        self.db.flush()
        return user

    def touch_last_login(self, user: User, at: datetime) -> None:
        user.last_login_at = at
        self.db.add(user)


class RefreshTokenRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        *,
        user_id: int,
        jti: str,
        token: str,
        expires_at: datetime,
    ) -> RefreshToken:
        row = RefreshToken(
            user_id=user_id,
            jti=jti,
            token_hash=hash_token(token),
            expires_at=expires_at,
            is_revoked=False,
        )
        self.db.add(row)
        self.db.flush()
        return row

    def get_by_jti(self, jti: str) -> RefreshToken | None:
        return self.db.scalar(select(RefreshToken).where(RefreshToken.jti == jti))

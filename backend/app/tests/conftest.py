import os

os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = "sqlite:///./data/test.db"
os.environ["JWT_SECRET"] = "test-jwt-secret-long-enough-for-hs256-123456"
os.environ["QR_SIGNING_SECRET"] = "test-qr-secret-long-enough-for-hmac-123456"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import select  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.db.seed import seed_database  # noqa: E402
from app.db.session import SessionLocal, engine  # noqa: E402
from app.main import create_app  # noqa: E402
from app.models import AuditLog  # noqa: E402


@pytest.fixture
def client():
    # Recreate schema in place. On Windows an open SQLite connection prevents unlinking the file.
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_database(db)
    with TestClient(create_app()) as test_client:
        yield test_client
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session(client):
    with SessionLocal() as db:
        yield db


def audit_actions(db_session, action: str) -> int:
    return len(
        db_session.scalars(select(AuditLog).where(AuditLog.action == action)).all()
    )

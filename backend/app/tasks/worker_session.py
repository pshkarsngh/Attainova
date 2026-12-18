from contextlib import contextmanager

from sqlalchemy.orm import Session

from app.db.session import SessionLocal


@contextmanager
def worker_session() -> Session:
    with SessionLocal() as session:
        yield session

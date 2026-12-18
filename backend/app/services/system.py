from sqlalchemy.orm import Session

from app.core.config import settings
from app.repositories.system import SystemRepository


class SystemService:
    def __init__(self, db: Session) -> None:
        self.repository = SystemRepository(db)

    def health(self) -> dict[str, str]:
        model_version = self.repository.active_model_version()
        return {
            "status": "ok" if self.repository.database_ok() else "error",
            "db": "ok" if self.repository.database_ok() else "error",
            "model": model_version or "none",
            "version": settings.app_version,
        }

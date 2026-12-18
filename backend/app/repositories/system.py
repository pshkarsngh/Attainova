from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.models.system import OcrModelVersion


class SystemRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def database_ok(self) -> bool:
        return self.db.execute(text("SELECT 1")).scalar_one() == 1

    def active_model_version(self) -> str | None:
        return self.db.scalar(
            select(OcrModelVersion.version).where(OcrModelVersion.is_active.is_(True))
        )

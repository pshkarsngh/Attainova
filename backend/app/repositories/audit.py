from sqlalchemy.orm import Session

from app.models.system import AuditLog


class AuditRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def log(
        self,
        *,
        action: str,
        actor_id: int | None,
        actor_role: str | None,
        entity_type: str | None,
        entity_id: str | None,
        details: dict,
        ip_address: str | None,
        user_agent: str | None,
        correlation_id: str | None,
    ) -> AuditLog:
        row = AuditLog(
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details,
            ip_address=ip_address,
            user_agent=user_agent,
            correlation_id=correlation_id,
        )
        self.db.add(row)
        self.db.flush()
        return row

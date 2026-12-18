from pathlib import Path
from typing import Any

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import DomainError, ErrorCode
from app.core.logging import log_event
from app.models.academics import AttainmentConfig, CourseOffering, Subject
from app.models.identity import StudentProfile
from app.models.results import CalculationRun, SeeMark
from app.models.submissions import QuestionMark, Submission
from app.services.access import require_teacher_offering
from app.services.audit import AuditService


class ReportService:
    def __init__(self, db: Session, actor, ip: str | None = None, user_agent: str | None = None):
        self.db = db
        self.actor = actor
        self.ip = ip
        self.user_agent = user_agent
        self.audit = AuditService(db)

    def _offering(self, offering_id: int) -> CourseOffering:
        return require_teacher_offering(self.db, self.actor, offering_id)

    def class_marks(self, offering_id: int) -> list[dict[str, Any]]:
        self._offering(offering_id)
        from app.models.assessment import Exam

        rows = self.db.execute(
            select(
                Submission.student_id,
                StudentProfile.roll_no,
                func.sum(QuestionMark.marks_obtained).label("total"),
            )
            .join(QuestionMark, QuestionMark.submission_id == Submission.id)
            .join(StudentProfile, StudentProfile.id == Submission.student_id)
            .join(Exam, Exam.id == Submission.exam_id)
            .where(Exam.course_offering_id == offering_id, Submission.status == "accepted")
            .group_by(Submission.student_id, StudentProfile.roll_no)
        ).all()
        return [
            {"student_id": r.student_id, "roll_no": r.roll_no, "total_marks": float(r.total or 0)}
            for r in rows
        ]

    def list_calculation_runs(self, offering_id: int) -> list[dict[str, Any]]:
        self._offering(offering_id)
        rows = self.db.scalars(
            select(CalculationRun).where(CalculationRun.course_offering_id == offering_id)
        ).all()
        return [
            {
                "id": row.id,
                "status": row.status,
                "reason_code": row.rejection_code if hasattr(row, "rejection_code") else row.reason_code,
                "created_at": row.created_at.isoformat(),
            }
            for row in rows
        ]

    def export_xlsx(self, offering_id: int) -> dict[str, Any]:
        offering = self._offering(offering_id)
        subject = self.db.get(Subject, offering.subject_id)
        output_dir = Path(settings.export_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        path = output_dir / f"{subject.code}_{offering.academic_year}_{offering.semester}.xlsx"

        from openpyxl import Workbook

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Marks Summary"
        sheet.append(["Roll No", "Total Marks"])
        for row in self.class_marks(offering_id):
            sheet.append([row["roll_no"], row["total_marks"]])
        workbook.save(path)

        import hashlib

        checksum = hashlib.sha256(path.read_bytes()).hexdigest()
        from app.models.system import Export

        export = Export(
            course_offering_id=offering_id,
            type="xlsx",
            file_path=path.relative_to(Path(settings.upload_dir).parent).as_posix(),
            checksum=checksum,
            generated_by=self.actor.id if self.actor else None,
        )
        self.db.add(export)
        self.audit.log(
            action="EXPORT_GENERATED",
            actor_id=self.actor.id if self.actor else None,
            actor_role=self.actor.role if self.actor else None,
            entity_type="exports",
            entity_id=export.id,
            details={"type": "xlsx"},
            ip_address=self.ip,
            user_agent=self.user_agent,
        )
        self.db.commit()
        log_event("EXPORT_GENERATED", export_id=export.id, offering_id=offering_id)
        return {"id": export.id, "type": "xlsx", "file_path": export.file_path}

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.deps import CurrentUser
from app.core.errors import DomainError, ErrorCode
from app.core.security import create_qr_token
from app.models.academics import CourseOutcome, StudentEnrollment
from app.models.assessment import Exam, ExamQuestion, Marksheet, TemplateVersion
from app.models.identity import StudentProfile
from app.services.access import require_student_offering, require_teacher_offering
from app.services.audit import AuditService


def build_template_geometry(questions: list[ExamQuestion]) -> dict[str, Any]:
    digit_boxes: list[dict[str, Any]] = []
    y = 0.20
    for question in questions:
        for box_index in range(question.box_count):
            digit_boxes.append(
                {
                    "question_id": question.id,
                    "box_index": box_index,
                    "x": 0.12 + box_index * 0.03,
                    "y": y,
                    "w": 0.018,
                    "h": 0.026,
                }
            )
        y += 0.035
        if y > 0.90:
            y = 0.20
    return {
        "page_size": "A4",
        "width_px": 2480,
        "height_px": 3508,
        "qr_region": {"x": 0.78, "y": 0.02, "w": 0.19, "h": 0.11},
        "fiducials": [
            {"x": 0.04, "y": 0.04},
            {"x": 0.96, "y": 0.04},
            {"x": 0.04, "y": 0.96},
            {"x": 0.96, "y": 0.96},
        ],
        "digit_boxes": digit_boxes,
    }


class ExamService:
    def __init__(
        self,
        db: Session,
        actor: CurrentUser,
        ip: str | None = None,
        user_agent: str | None = None,
    ) -> None:
        self.db = db
        self.actor = actor
        self.ip = ip
        self.user_agent = user_agent
        self.audit = AuditService(db)

    def _log(self, action: str, entity_type: str, entity_id: int, details: dict | None = None) -> None:
        self.audit.log(
            action=action,
            actor_id=self.actor.id,
            actor_role=self.actor.role,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details or {},
            ip_address=self.ip,
            user_agent=self.user_agent,
        )

    def _teacher_exam(self, exam_id: int, offering_id: int | None = None) -> Exam:
        exam = self.db.get(Exam, exam_id)
        if exam is None:
            raise DomainError(ErrorCode.NOT_FOUND)
        require_teacher_offering(self.db, self.actor, exam.course_offering_id)
        if offering_id is not None and exam.course_offering_id != offering_id:
            raise DomainError(ErrorCode.FORBIDDEN_OBJECT)
        return exam

    def create_exam(
        self,
        *,
        course_offering_id: int,
        name: str,
        type_: str,
        max_marks: float,
        exam_date: Any,
    ) -> Exam:
        require_teacher_offering(self.db, self.actor, course_offering_id)
        row = Exam(
            course_offering_id=course_offering_id,
            name=name,
            type=type_,
            max_marks=max_marks,
            exam_date=exam_date,
            status="draft",
        )
        self.db.add(row)
        self.db.flush()
        self._log("EXAM_CREATED", "exams", row.id, {"type": type_})
        self.db.commit()
        return row

    def add_question(self, *, exam_id: int, values: dict) -> ExamQuestion:
        exam = self._teacher_exam(exam_id)
        if exam.status != "draft":
            raise DomainError(ErrorCode.VALIDATION_ERROR, "Exam is not editable after publish.")
        if self.db.get(CourseOutcome, values["co_id"]) is None:
            raise DomainError(ErrorCode.NOT_FOUND, "Course outcome not found.")
        row = ExamQuestion(exam_id=exam_id, **values)
        self.db.add(row)
        self.db.flush()
        self._log("QUESTION_ADDED", "exam_questions", row.id, {"exam_id": exam_id})
        self.db.commit()
        return row

    def publish_exam(self, exam_id: int) -> Exam:
        exam = self._teacher_exam(exam_id)
        questions = self.db.scalars(select(ExamQuestion).where(ExamQuestion.exam_id == exam_id)).all()
        if not questions or any(q.co_id is None for q in questions):
            raise DomainError(ErrorCode.VALIDATION_ERROR, "Every question must have a CO before publish.")
        exam.status = "published"
        self.db.add(exam)
        self._log("EXAM_PUBLISHED", "exams", exam.id, {})
        self.db.commit()
        return exam

    def generate_templates(self, exam_id: int) -> dict[str, int]:
        exam = self._teacher_exam(exam_id)
        if exam.status != "published":
            raise DomainError(ErrorCode.EXAM_NOT_PUBLISHED)
        questions = self.db.scalars(
            select(ExamQuestion).where(ExamQuestion.exam_id == exam_id).order_by(ExamQuestion.sort_order)
        ).all()
        geometry = build_template_geometry(questions)
        version = self.db.scalar(
            select(TemplateVersion).where(TemplateVersion.code == f"marksheet-exam-{exam_id}-v1")
        )
        generated = 0
        reused = 0
        if version is None:
            version = TemplateVersion(
                code=f"marksheet-exam-{exam_id}-v1",
                page_size=geometry["page_size"],
                width_px=geometry["width_px"],
                height_px=geometry["height_px"],
                qr_region=geometry["qr_region"],
                fiducials=geometry["fiducials"],
                digit_boxes=geometry["digit_boxes"],
                is_active=True,
            )
            self.db.add(version)
            self.db.flush()

        students = self.db.scalars(
            select(StudentProfile.id)
            .join(StudentEnrollment, StudentEnrollment.student_id == StudentProfile.id)
            .where(StudentEnrollment.course_offering_id == exam.course_offering_id)
        ).all()
        now = datetime.now(timezone.utc)
        for student_id in students:
            existing = self.db.scalar(
                select(Marksheet).where(
                    Marksheet.student_id == student_id,
                    Marksheet.exam_id == exam_id,
                )
            )
            if existing:
                reused += 1
                continue
            token = create_qr_token(
                student_id=student_id,
                exam_id=exam_id,
                template_version_id=version.id,
                ttl_minutes=settings.qr_ttl_minutes,
            )
            payload_parts = token.split(".")
            nonce = payload_parts[1]
            self.db.add(
                Marksheet(
                    student_id=student_id,
                    exam_id=exam_id,
                    template_version_id=version.id,
                    qr_payload=token,
                    nonce=nonce,
                    issued_at=now,
                    expires_at=now + timedelta(minutes=settings.qr_ttl_minutes),
                    status="issued",
                )
            )
            generated += 1
        self.db.flush()
        self._log(
            "TEMPLATES_GENERATED",
            "exams",
            exam_id,
            {"generated": generated, "reused": reused},
        )
        self.db.commit()
        return {"generated": generated, "reused": reused}

    def student_exams(self) -> list[dict[str, Any]]:
        profile_id = None
        if self.actor.role == "student":
            from app.services.access import student_profile_id

            profile_id = student_profile_id(self.db, self.actor)
            if profile_id is None:
                return []
        exams = self.db.scalars(
            select(Exam)
            .join(StudentEnrollment, StudentEnrollment.course_offering_id == Exam.course_offering_id)
            .where(
                Exam.status == "published",
                (StudentEnrollment.student_id == profile_id)
                if profile_id is not None
                else True,
            )
        ).all()
        result: list[dict[str, Any]] = []
        from app.models.academics import CourseOffering, Subject

        for exam in exams:
            offering = self.db.get(CourseOffering, exam.course_offering_id)
            subject = self.db.get(Subject, offering.subject_id) if offering else None
            has_marksheet = False
            if profile_id is not None:
                has_marksheet = (
                    self.db.scalar(
                        select(Marksheet.id).where(
                            Marksheet.student_id == profile_id,
                            Marksheet.exam_id == exam.id,
                        )
                    )
                    is not None
                )
            result.append(
                {
                    "exam": {
                        "id": exam.id,
                        "course_offering_id": exam.course_offering_id,
                        "name": exam.name,
                        "type": exam.type,
                        "max_marks": float(exam.max_marks),
                        "status": exam.status,
                    },
                    "offering_id": exam.course_offering_id,
                    "subject_code": subject.code if subject else "",
                    "subject_name": subject.name if subject else "",
                    "has_marksheet": has_marksheet,
                }
            )
        return result

    def my_marksheet(self, exam_id: int) -> Marksheet:
        from app.services.access import student_profile_id

        profile_id = student_profile_id(self.db, self.actor)
        if profile_id is None:
            raise DomainError(ErrorCode.FORBIDDEN_ROLE)
        exam = self.db.get(Exam, exam_id)
        if exam is None:
            raise DomainError(ErrorCode.NOT_FOUND)
        require_student_offering(self.db, self.actor, exam.course_offering_id)
        marksheet = self.db.scalar(
            select(Marksheet).where(
                Marksheet.student_id == profile_id,
                Marksheet.exam_id == exam_id,
            )
        )
        if marksheet is None:
            raise DomainError(ErrorCode.NOT_FOUND)
        return marksheet

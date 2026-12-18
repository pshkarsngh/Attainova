from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import CurrentUser
from app.core.errors import DomainError, ErrorCode
from app.core.security import hash_password
from app.models.academics import (
    AttainmentConfig,
    CoPoMap,
    CourseOffering,
    CourseOutcome,
    Program,
    ProgramOutcome,
    StudentEnrollment,
    Subject,
)
from app.models.identity import StudentProfile, TeacherProfile, User
from app.services.audit import AuditService


class SetupService:
    def __init__(self, db: Session, actor: CurrentUser, ip: str | None = None, user_agent: str | None = None):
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

    def create_program(self, *, code: str, name: str) -> Program:
        if self.db.scalar(select(Program).where(Program.code == code)):
            raise DomainError(ErrorCode.VALIDATION_ERROR, "Program code already exists.")
        row = Program(code=code, name=name, is_active=True)
        self.db.add(row)
        self.db.flush()
        self._log("PROGRAM_CREATED", "programs", row.id, {"code": code})
        self.db.commit()
        return row

    def create_subject(self, *, code: str, name: str, semester: str, academic_year: str) -> Subject:
        if self.db.scalar(select(Subject).where(Subject.code == code)):
            raise DomainError(ErrorCode.VALIDATION_ERROR, "Subject code already exists.")
        row = Subject(code=code, name=name, semester=semester, academic_year=academic_year, is_active=True)
        self.db.add(row)
        self.db.flush()
        self._log("SUBJECT_CREATED", "subjects", row.id, {"code": code})
        self.db.commit()
        return row

    def create_user(
        self,
        *,
        email: str,
        full_name: str,
        password: str,
        role: str,
        roll_no: str | None,
        employee_code: str | None,
    ) -> User:
        normalized = email.strip().lower()
        if self.db.scalar(select(User).where(User.email == normalized)):
            raise DomainError(ErrorCode.VALIDATION_ERROR, "Email already exists.")
        user = User(
            email=normalized,
            full_name=full_name,
            password_hash=hash_password(password),
            role=role,
            is_active=True,
        )
        self.db.add(user)
        self.db.flush()
        if role == "student":
            if not roll_no:
                raise DomainError(ErrorCode.VALIDATION_ERROR, "roll_no is required for students.")
            self.db.add(StudentProfile(user_id=user.id, roll_no=roll_no))
        elif role == "teacher":
            self.db.add(
                TeacherProfile(
                    user_id=user.id,
                    employee_code=employee_code,
                    department=None,
                )
            )
        self.db.flush()
        self._log("USER_CREATED", "users", user.id, {"role": role})
        self.db.commit()
        return user

    def create_course_offering(
        self,
        *,
        subject_id: int,
        teacher_id: int,
        program_id: int | None,
        batch: str | None,
        section: str | None,
        academic_year: str,
        semester: str,
    ) -> CourseOffering:
        if self.db.get(Subject, subject_id) is None:
            raise DomainError(ErrorCode.NOT_FOUND, "Subject not found.")
        teacher = self.db.get(TeacherProfile, teacher_id)
        if teacher is None:
            raise DomainError(ErrorCode.NOT_FOUND, "Teacher profile not found.")
        existing = self.db.scalar(
            select(CourseOffering).where(
                CourseOffering.subject_id == subject_id,
                CourseOffering.academic_year == academic_year,
                CourseOffering.semester == semester,
                CourseOffering.section == section,
            )
        )
        if existing:
            raise DomainError(ErrorCode.VALIDATION_ERROR, "Course offering already exists.")
        row = CourseOffering(
            subject_id=subject_id,
            teacher_id=teacher_id,
            program_id=program_id,
            batch=batch,
            section=section,
            academic_year=academic_year,
            semester=semester,
            is_active=True,
        )
        self.db.add(row)
        self.db.flush()
        self._log("COURSE_OFFERING_CREATED", "course_offerings", row.id, {"subject_id": subject_id})
        self.db.commit()
        return row

    def enroll(self, *, student_id: int, course_offering_id: int) -> StudentEnrollment:
        if self.db.get(StudentProfile, student_id) is None:
            raise DomainError(ErrorCode.NOT_FOUND, "Student profile not found.")
        if self.db.get(CourseOffering, course_offering_id) is None:
            raise DomainError(ErrorCode.NOT_FOUND, "Course offering not found.")
        exists = self.db.scalar(
            select(StudentEnrollment).where(
                StudentEnrollment.student_id == student_id,
                StudentEnrollment.course_offering_id == course_offering_id,
            )
        )
        if exists:
            return exists
        row = StudentEnrollment(
            student_id=student_id,
            course_offering_id=course_offering_id,
            enrolled_at=datetime.now(timezone.utc),
        )
        self.db.add(row)
        self.db.flush()
        self._log("STUDENT_ENROLLED", "student_enrollments", row.id, {"student_id": student_id})
        self.db.commit()
        return row

    def create_course_outcome(
        self, *, course_offering_id: int, code: str, description: str | None
    ) -> CourseOutcome:
        row = CourseOutcome(
            course_offering_id=course_offering_id,
            code=code,
            description=description,
            is_active=True,
        )
        self.db.add(row)
        self.db.flush()
        self._log("CO_CREATED", "course_outcomes", row.id, {"code": code})
        self.db.commit()
        return row

    def create_program_outcome(
        self, *, program_id: int, code: str, type_: str, description: str | None
    ) -> ProgramOutcome:
        row = ProgramOutcome(program_id=program_id, code=code, type=type_, description=description)
        self.db.add(row)
        self.db.flush()
        self._log("PO_CREATED", "program_outcomes", row.id, {"code": code, "type": type_})
        self.db.commit()
        return row

    def upsert_co_po_map(self, *, course_offering_id: int, mappings: list[dict]) -> int:
        count = 0
        for item in mappings:
            row = self.db.scalar(
                select(CoPoMap).where(
                    CoPoMap.course_offering_id == course_offering_id,
                    CoPoMap.co_id == item["co_id"],
                    CoPoMap.po_id == item["po_id"],
                )
            )
            if row is None:
                row = CoPoMap(
                    course_offering_id=course_offering_id,
                    co_id=item["co_id"],
                    po_id=item["po_id"],
                    level=item["level"],
                )
                self.db.add(row)
            else:
                row.level = item["level"]
            count += 1
        self.db.flush()
        self._log(
            "CO_PO_MAP_UPDATED",
            "co_po_map",
            course_offering_id,
            {"mapping_count": count},
        )
        self.db.commit()
        return count

    def create_attainment_config(self, values: dict) -> AttainmentConfig:
        row = AttainmentConfig(version=1, **values)
        latest = self.db.scalar(select(AttainmentConfig).order_by(AttainmentConfig.id.desc()))
        if latest:
            row.version = latest.version + 1
        self.db.add(row)
        self.db.flush()
        self._log("CONFIG_CHANGED", "attainment_configs", row.id, {"version": row.version})
        self.db.commit()
        return row

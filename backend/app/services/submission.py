from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import CurrentUser
from app.core.errors import DomainError, ErrorCode
from app.core.logging import log_event
from app.core.queue import enqueue_job
from app.core.security import decode_and_verify_qr
from app.models.academics import StudentEnrollment
from app.models.assessment import Exam, Marksheet
from app.models.identity import StudentProfile
from app.models.submissions import Submission
from app.services.access import require_student_offering, student_profile_id
from app.services.audit import AuditService
from app.services.image_validation import ValidatedImage, validate_and_store_image


class SubmissionValidationError(Exception):
    def __init__(self, code: ErrorCode, message: str | None = None):
        self.code = code
        self.message = message


class SubmissionService:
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

    def _profile_id(self) -> int:
        profile_id = student_profile_id(self.db, self.actor)
        if profile_id is None:
            raise DomainError(ErrorCode.FORBIDDEN_ROLE)
        return profile_id

    def _reject(self, submission: Submission, code: ErrorCode, message: str | None = None) -> None:
        submission.status = "rejected"
        submission.rejection_code = code.value
        self.db.add(submission)
        self.audit.log(
            action="SUBMISSION_REJECTED",
            actor_id=self.actor.id,
            actor_role=self.actor.role,
            entity_type="submissions",
            entity_id=submission.id,
            details={"reason": code.value, "message": message or code.value},
            ip_address=self.ip,
            user_agent=self.user_agent,
        )
        self.db.commit()
        log_event("SUBMISSION_REJECTED", submission_id=submission.id, reason=code.value)

    def create_upload(
        self,
        *,
        exam_id: int,
        filename: str,
        content: bytes,
        idempotency_key: str,
    ) -> Submission:
        profile_id = self._profile_id()
        exam = self.db.get(Exam, exam_id)
        if exam is None:
            raise DomainError(ErrorCode.NOT_FOUND)
        require_student_offering(self.db, self.actor, exam.course_offering_id)
        if exam.status != "published":
            raise DomainError(ErrorCode.EXAM_NOT_PUBLISHED)

        existing = self.db.scalar(
            select(Submission).where(Submission.idempotency_key == idempotency_key)
        )
        if existing:
            return existing

        accepted = self.db.scalar(
            select(Submission.id).where(
                Submission.student_id == profile_id,
                Submission.exam_id == exam_id,
                Submission.status == "accepted",
            )
        )
        if accepted:
            raise DomainError(ErrorCode.DUPLICATE_ACCEPTED)

        submission = Submission(
            student_id=profile_id,
            exam_id=exam_id,
            image_path="pending",
            image_hash="pending",
            mime_type="pending",
            status="created",
            ip_address=self.ip,
            user_agent=self.user_agent,
            idempotency_key=idempotency_key,
        )
        self.db.add(submission)
        self.db.flush()

        try:
            validated: ValidatedImage = validate_and_store_image(
                filename=filename,
                content=content,
                exam_id=exam_id,
                submission_id=submission.id,
            )
            submission.image_path = validated.relative_path
            submission.image_hash = validated.image_hash
            submission.mime_type = validated.mime_type
            submission.width = validated.width
            submission.height = validated.height

            if not validated.qr_payload:
                raise SubmissionValidationError(ErrorCode.QR_MISSING)
            payload = decode_and_verify_qr(validated.qr_payload)
            if payload.get("sid") != profile_id or payload.get("eid") != exam_id:
                raise SubmissionValidationError(ErrorCode.QR_IDENTITY_MISMATCH)

            marksheet = self.db.scalar(
                select(Marksheet).where(
                    Marksheet.nonce == payload.get("n"),
                    Marksheet.student_id == profile_id,
                    Marksheet.exam_id == exam_id,
                )
            )
            if marksheet is None:
                raise SubmissionValidationError(ErrorCode.QR_INVALID_SIGNATURE)
            if marksheet.status != "issued":
                raise SubmissionValidationError(ErrorCode.QR_REUSED)
            if datetime.now(timezone.utc) > marksheet.expires_at:
                raise SubmissionValidationError(ErrorCode.QR_EXPIRED)

            duplicate_image = self.db.scalar(
                select(Submission.id).where(
                    Submission.image_hash == validated.image_hash,
                    Submission.id != submission.id,
                )
            )
            if duplicate_image:
                raise SubmissionValidationError(ErrorCode.DUPLICATE_IMAGE_HASH)

            marksheet.status = "used"
            self.db.add(marksheet)
            submission.marksheet_id = marksheet.id
            self.audit.log(
                action="SUBMISSION_CREATED",
                actor_id=self.actor.id,
                actor_role=self.actor.role,
                entity_type="submissions",
                entity_id=submission.id,
                details={"exam_id": exam_id, "image_hash": validated.image_hash},
                ip_address=self.ip,
                user_agent=self.user_agent,
            )
            self.db.commit()
            enqueue_job("app.tasks.ocr.process_submission", submission.id)
            return submission
        except DomainError as exc:
            self._reject(submission, exc.code, exc.message)
            return submission
        except SubmissionValidationError as exc:
            self._reject(submission, exc.code, exc.message)
            return submission

    def status(self, submission_id: int) -> Submission:
        profile_id = self._profile_id()
        row = self.db.get(Submission, submission_id)
        if row is None:
            raise DomainError(ErrorCode.NOT_FOUND)
        if row.student_id != profile_id and self.actor.role != "admin":
            raise DomainError(ErrorCode.FORBIDDEN_OBJECT)
        return row

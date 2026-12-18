"""OCR/marks processing tasks (worker-side)."""

from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import DomainError, ErrorCode
from app.core.logging import log_event
from app.models.assessment import ExamQuestion, Marksheet, TemplateVersion
from app.models.submissions import OcrPrediction, QuestionMark, Submission
from app.services.audit import AuditService
from app.services.ocr import BoxPrediction, DigitClassifier
from app.tasks.worker_session import worker_session


def _aggregate(boxes: list[BoxPrediction], questions: list[ExamQuestion]) -> tuple[list[tuple[int, float, float]], float]:
    by_question: dict[int, list[BoxPrediction]] = {}
    for box in boxes:
        by_question.setdefault(box.question_id, []).append(box)
    aggregated: list[tuple[int, float, float]] = []
    for question in questions:
        q_boxes = sorted(by_question.get(question.id, []), key=lambda b: b.box_index)
        if not q_boxes:
            raise DomainError(ErrorCode.BOX_DETECTION_FAILED)
        digits = [b.value or 0 for b in q_boxes]
        marks = float("".join(str(d) for d in digits))
        question_confidence = min(b.confidence for b in q_boxes)
        min_gap = min(1.0 - b.second_confidence for b in q_boxes)
        aggregated.append((question.id, marks, min(question_confidence, min_gap)))
    overall = min(item[2] for item in aggregated)
    return aggregated, overall


def _reject(db: Session, submission: Submission, code: ErrorCode) -> dict[str, int | str]:
    submission.status = "rejected"
    submission.rejection_code = code.value
    db.add(submission)
    AuditService(db).log(
        action="SUBMISSION_REJECTED",
        actor_id=None,
        actor_role="worker",
        entity_type="submissions",
        entity_id=submission.id,
        details={"reason": code.value},
    )
    db.commit()
    return {"submission_id": submission.id, "status": "rejected", "reason": code.value}


def process_submission(submission_id: int) -> dict[str, int | str]:
    """OCR worker entrypoint: fail closed, persist predictions, accept/reject."""
    log_event("OCR_JOB_RECEIVED", submission_id=submission_id)
    with worker_session() as db:
        submission = db.get(Submission, submission_id)
        if submission is None:
            return {"submission_id": submission_id, "status": "missing"}
        if submission.status in {"accepted", "rejected"}:
            return {"submission_id": submission_id, "status": submission.status}

        marksheet = db.get(Marksheet, submission.marksheet_id) if submission.marksheet_id else None
        template = (
            db.get(TemplateVersion, marksheet.template_version_id)
            if marksheet
            else db.scalar(select_active_template(db))
        )
        if template is None:
            return _reject(db, submission, ErrorCode.BOX_DETECTION_FAILED)

        questions = (
            db.query(ExamQuestion)
            .filter(ExamQuestion.exam_id == submission.exam_id)
            .order_by(ExamQuestion.sort_order)
            .all()
        )
        classifier = DigitClassifier()
        try:
            image_path = Path(settings.upload_dir).parent / submission.image_path
            boxes = classifier.predict_boxes(str(image_path), template)
            for box in boxes:
                db.add(
                    OcrPrediction(
                        submission_id=submission.id,
                        question_id=box.question_id,
                        box_index=box.box_index,
                        predicted_class="empty" if box.value is None else str(box.value),
                        confidence=box.confidence,
                        second_class=None,
                        second_confidence=box.second_confidence,
                        model_version_id=submission.model_version_id,
                    )
                )
            aggregated, confidence = _aggregate(boxes, questions)
            for question_id, marks, question_confidence in aggregated:
                question = next(q for q in questions if q.id == question_id)
                if marks > float(question.max_marks):
                    raise DomainError(ErrorCode.MARK_OUT_OF_RANGE)
                if question_confidence < settings.ocr_min_question_confidence:
                    raise DomainError(ErrorCode.LOW_CONFIDENCE_DIGIT)
                db.add(
                    QuestionMark(
                        submission_id=submission.id,
                        question_id=question_id,
                        marks_obtained=marks,
                        confidence=question_confidence,
                    )
                )
            submission.status = "accepted"
            submission.rejection_code = None
            submission.confidence = confidence
            db.add(submission)
            AuditService(db).log(
                action="SUBMISSION_ACCEPTED",
                actor_id=None,
                actor_role="worker",
                entity_type="submissions",
                entity_id=submission.id,
                details={"confidence": confidence},
            )
            db.commit()
            return {"submission_id": submission_id, "status": "accepted"}
        except DomainError as exc:
            return _reject(db, submission, exc.code)


def select_active_template(db: Session):
    from sqlalchemy import select

    return select(TemplateVersion).where(TemplateVersion.is_active.is_(True))

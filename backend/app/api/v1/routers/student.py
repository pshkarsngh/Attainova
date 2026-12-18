from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import CurrentUser, get_db, require_roles
from app.schemas.assessment import MarksheetOut, StudentEnrolledExamOut
from app.services.exam import ExamService

router = APIRouter(prefix="/student", tags=["student"])


@router.get("/exams", response_model=list[StudentEnrolledExamOut])
def my_exams(user: CurrentUser = Depends(require_roles("student", "admin")), db: Session = Depends(get_db)):
    return ExamService(db, user).student_exams()


@router.get("/marksheets/{exam_id}", response_model=MarksheetOut)
def my_marksheet(exam_id: int, user: CurrentUser = Depends(require_roles("student", "admin")), db: Session = Depends(get_db)):
    row = ExamService(db, user).my_marksheet(exam_id)
    return MarksheetOut(
        id=row.id,
        exam_id=row.exam_id,
        qr_payload=row.qr_payload,
        expires_at=row.expires_at.isoformat(),
        status=row.status,
    )

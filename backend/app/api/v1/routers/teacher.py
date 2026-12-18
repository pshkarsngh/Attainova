from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.deps import CurrentUser, get_db, require_roles
from app.schemas.assessment import ExamCreate, ExamQuestionCreate, TemplateGenerateOut
from app.services.access import require_teacher_offering
from app.services.exam import ExamService

router = APIRouter(prefix="/teacher", tags=["teacher"])


def _actor(user: CurrentUser, request: Request, db: Session) -> ExamService:
    return ExamService(db, user, request.client.host if request.client else None, request.headers.get("user-agent"))


@router.post("/exams", status_code=201)
def create_exam(
    course_offering_id: int,
    payload: ExamCreate,
    request: Request,
    user: CurrentUser = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
):
    row = _actor(user, request, db).create_exam(
        course_offering_id=course_offering_id,
        name=payload.name,
        type_=payload.type,
        max_marks=payload.max_marks,
        exam_date=payload.exam_date,
    )
    return {"id": row.id, "name": row.name, "type": row.type, "status": row.status}


@router.post("/exams/{exam_id}/questions", status_code=201)
def add_question(
    exam_id: int,
    payload: ExamQuestionCreate,
    request: Request,
    user: CurrentUser = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
):
    row = _actor(user, request, db).add_question(exam_id=exam_id, values=payload.model_dump())
    return {"id": row.id, "question_no": row.question_no, "max_marks": row.max_marks}


@router.post("/exams/{exam_id}/publish")
def publish_exam(
    exam_id: int,
    request: Request,
    user: CurrentUser = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
):
    row = _actor(user, request, db).publish_exam(exam_id)
    return {"id": row.id, "status": row.status}


@router.post("/exams/{exam_id}/generate-templates", response_model=TemplateGenerateOut)
def generate_templates(
    exam_id: int,
    request: Request,
    user: CurrentUser = Depends(require_roles("teacher", "admin")),
    db: Session = Depends(get_db),
):
    return _actor(user, request, db).generate_templates(exam_id)

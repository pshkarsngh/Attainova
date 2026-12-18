from datetime import date

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.academics import StrictModel


class ExamCreate(StrictModel):
    name: str = Field(min_length=1, max_length=200)
    type: str = Field(pattern="^(cie1|cie2|cie3)$")
    max_marks: float = Field(gt=0)
    exam_date: date | None = None


class ExamQuestionCreate(StrictModel):
    question_no: int = Field(gt=0)
    sub_question_no: int = Field(default=0, ge=0)
    max_marks: float = Field(gt=0)
    co_id: int
    box_count: int = Field(default=2, ge=1, le=4)
    sort_order: int = Field(default=0, ge=0)


class ExamOut(StrictModel):
    id: int
    course_offering_id: int
    name: str
    type: str
    max_marks: float
    status: str


class ExamQuestionOut(StrictModel):
    id: int
    exam_id: int
    question_no: int
    sub_question_no: int
    max_marks: float
    co_id: int | None
    box_count: int


class TemplateGenerateOut(StrictModel):
    exam_id: int
    generated: int
    reused: int


class MarksheetOut(StrictModel):
    id: int
    exam_id: int
    qr_payload: str
    expires_at: str
    status: str


class StudentEnrolledExamOut(StrictModel):
    exam: ExamOut
    offering_id: int
    subject_code: str
    subject_name: str
    has_marksheet: bool

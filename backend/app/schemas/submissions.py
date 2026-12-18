from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.schemas.academics import StrictModel


class UploadAccepted(StrictModel):
    submission_id: int
    status: str
    message: str


class SubmissionStatusOut(StrictModel):
    id: int
    exam_id: int
    status: str
    rejection_code: str | None
    confidence: float | None
    total_marks: float | None = None
    updated_at: datetime | None = None


class StudentResultOut(StrictModel):
    submission_id: int
    exam_id: int
    subject_code: str
    subject_name: str
    total_marks: float
    confidence: float | None

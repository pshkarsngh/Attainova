from fastapi import APIRouter, Depends, File, Form, Header, Request, UploadFile
from sqlalchemy.orm import Session

from app.core.deps import CurrentUser, get_db, require_roles
from app.core.rate_limit import enforce_rate_limit
from app.schemas.submissions import SubmissionStatusOut, UploadAccepted
from app.services.submission import SubmissionService

router = APIRouter(prefix="/submissions", tags=["submissions"])


@router.post("/upload", status_code=202, response_model=UploadAccepted)
async def upload(
    request: Request,
    exam_id: int = Form(...),
    file: UploadFile = File(...),
    idempotency_key: str = Header(...),
    user: CurrentUser = Depends(require_roles("student")),
    db: Session = Depends(get_db),
):
    enforce_rate_limit(request=request, scope="upload:user", limit=10, window_seconds=3600, subject=str(user.id))
    content = await file.read()
    submission = SubmissionService(
        db,
        user,
        request.client.host if request.client else None,
        request.headers.get("user-agent"),
    ).create_upload(
        exam_id=exam_id,
        filename=file.filename or "upload",
        content=content,
        idempotency_key=idempotency_key,
    )
    return UploadAccepted(
        submission_id=submission.id,
        status=submission.status,
        message="Processing started. Poll /submissions/{id}/status.",
    )


@router.get("/{submission_id}/status", response_model=SubmissionStatusOut)
def status(
    submission_id: int,
    user: CurrentUser = Depends(require_roles("student", "admin")),
    db: Session = Depends(get_db),
):
    row = SubmissionService(db, user).status(submission_id)
    return SubmissionStatusOut(
        id=row.id,
        exam_id=row.exam_id,
        status=row.status,
        rejection_code=row.rejection_code,
        confidence=float(row.confidence) if row.confidence is not None else None,
    )

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.deps import CurrentUser, get_db, require_roles
from app.services.report import ReportService

router = APIRouter(prefix="/teacher", tags=["reports"])


def _service(user: CurrentUser, request: Request, db: Session) -> ReportService:
    return ReportService(db, user, request.client.host if request.client else None, request.headers.get("user-agent"))


@router.get("/subjects/{offering_id}/marks")
def class_marks(offering_id: int, request: Request, user: CurrentUser = Depends(require_roles("teacher", "admin")), db: Session = Depends(get_db)):
    return _service(user, request, db).class_marks(offering_id)


@router.get("/subjects/{offering_id}/calculation-runs")
def calculation_runs(offering_id: int, request: Request, user: CurrentUser = Depends(require_roles("teacher", "admin")), db: Session = Depends(get_db)):
    return _service(user, request, db).list_calculation_runs(offering_id)


@router.post("/subjects/{offering_id}/export-excel")
def export_excel(offering_id: int, request: Request, user: CurrentUser = Depends(require_roles("teacher", "admin")), db: Session = Depends(get_db)):
    return _service(user, request, db).export_xlsx(offering_id)

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.deps import CurrentUser, admin_only, get_db
from app.schemas.academics import (
    AttainmentConfigCreate,
    CoPoMapBulkUpsert,
    CourseOfferingCreate,
    CourseOutcomeCreate,
    EnrollmentCreate,
    ProgramCreate,
    ProgramOutcomeCreate,
    SubjectCreate,
    UserCreate,
)
from app.services.setup import SetupService

router = APIRouter(prefix="/admin", tags=["admin"])


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post("/programs", status_code=201)
def create_program(payload: ProgramCreate, request: Request, user: CurrentUser = Depends(admin_only), db: Session = Depends(get_db)):
    return SetupService(db, user, _client_ip(request), request.headers.get("user-agent")).create_program(**payload.model_dump())


@router.post("/subjects", status_code=201)
def create_subject(payload: SubjectCreate, request: Request, user: CurrentUser = Depends(admin_only), db: Session = Depends(get_db)):
    return SetupService(db, user, _client_ip(request), request.headers.get("user-agent")).create_subject(**payload.model_dump())


@router.post("/users", status_code=201)
def create_user(payload: UserCreate, request: Request, user: CurrentUser = Depends(admin_only), db: Session = Depends(get_db)):
    row = SetupService(db, user, _client_ip(request), request.headers.get("user-agent")).create_user(**payload.model_dump())
    return {"id": row.id, "email": row.email, "full_name": row.full_name, "role": row.role, "is_active": row.is_active}


@router.post("/course-offerings", status_code=201)
def create_offering(payload: CourseOfferingCreate, request: Request, user: CurrentUser = Depends(admin_only), db: Session = Depends(get_db)):
    return SetupService(db, user, _client_ip(request), request.headers.get("user-agent")).create_course_offering(**payload.model_dump())


@router.post("/enrollments", status_code=201)
def enroll(payload: EnrollmentCreate, request: Request, user: CurrentUser = Depends(admin_only), db: Session = Depends(get_db)):
    return SetupService(db, user, _client_ip(request), request.headers.get("user-agent")).enroll(**payload.model_dump())


@router.post("/course-outcomes", status_code=201)
def create_co(payload: CourseOutcomeCreate, request: Request, user: CurrentUser = Depends(admin_only), db: Session = Depends(get_db)):
    data = payload.model_dump()
    data["course_offering_id"] = data.pop("course_offering_id")
    return SetupService(db, user, _client_ip(request), request.headers.get("user-agent")).create_course_outcome(**data)


@router.post("/program-outcomes", status_code=201)
def create_po(payload: ProgramOutcomeCreate, request: Request, user: CurrentUser = Depends(admin_only), db: Session = Depends(get_db)):
    data = payload.model_dump()
    data["type_"] = data.pop("type")
    return SetupService(db, user, _client_ip(request), request.headers.get("user-agent")).create_program_outcome(**data)


@router.put("/co-po-map")
def upsert_co_po(payload: CoPoMapBulkUpsert, request: Request, user: CurrentUser = Depends(admin_only), db: Session = Depends(get_db)):
    count = SetupService(db, user, _client_ip(request), request.headers.get("user-agent")).upsert_co_po_map(
        course_offering_id=payload.course_offering_id,
        mappings=[item.model_dump() for item in payload.mappings],
    )
    return {"updated": count}


@router.post("/attainment-config", status_code=201)
def create_config(payload: AttainmentConfigCreate, request: Request, user: CurrentUser = Depends(admin_only), db: Session = Depends(get_db)):
    row = SetupService(db, user, _client_ip(request), request.headers.get("user-agent")).create_attainment_config(payload.model_dump())
    return {"id": row.id, "version": row.version}

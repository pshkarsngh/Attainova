from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import CurrentUser
from app.core.errors import DomainError, ErrorCode
from app.models.academics import CourseOffering, StudentEnrollment
from app.models.identity import StudentProfile, TeacherProfile


def teacher_profile_id(db: Session, user: CurrentUser) -> int | None:
    if user.role != "teacher":
        return None
    return db.scalar(select(TeacherProfile.id).where(TeacherProfile.user_id == user.id))


def student_profile_id(db: Session, user: CurrentUser) -> int | None:
    if user.role != "student":
        return None
    return db.scalar(select(StudentProfile.id).where(StudentProfile.user_id == user.id))


def require_teacher_offering(db: Session, user: CurrentUser, offering_id: int) -> CourseOffering:
    offering = db.get(CourseOffering, offering_id)
    if offering is None or not offering.is_active:
        raise DomainError(ErrorCode.NOT_FOUND)
    if user.role == "admin":
        return offering
    profile_id = teacher_profile_id(db, user)
    if profile_id is None or offering.teacher_id != profile_id:
        raise DomainError(ErrorCode.FORBIDDEN_OBJECT)
    return offering


def require_student_offering(db: Session, user: CurrentUser, offering_id: int) -> CourseOffering:
    offering = db.get(CourseOffering, offering_id)
    if offering is None or not offering.is_active:
        raise DomainError(ErrorCode.NOT_FOUND)
    if user.role == "admin":
        return offering
    profile_id = student_profile_id(db, user)
    if profile_id is None:
        raise DomainError(ErrorCode.FORBIDDEN_OBJECT)
    enrolled = db.scalar(
        select(StudentEnrollment.id).where(
            StudentEnrollment.student_id == profile_id,
            StudentEnrollment.course_offering_id == offering_id,
        )
    )
    if enrolled is None:
        raise DomainError(ErrorCode.FORBIDDEN_OBJECT)
    return offering

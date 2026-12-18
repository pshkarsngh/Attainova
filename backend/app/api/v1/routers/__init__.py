from app.api.v1.routers.admin import router as admin_router
from app.api.v1.routers.auth import router as auth_router
from app.api.v1.routers.reports import router as reports_router
from app.api.v1.routers.student import router as student_router
from app.api.v1.routers.submissions import router as submissions_router
from app.api.v1.routers.system import router as system_router
from app.api.v1.routers.teacher import router as teacher_router

__all__ = [
    "auth_router",
    "system_router",
    "admin_router",
    "teacher_router",
    "student_router",
    "submissions_router",
    "reports_router",
]

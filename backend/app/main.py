import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.routers import (
    admin_router,
    auth_router,
    reports_router,
    student_router,
    submissions_router,
    system_router,
    teacher_router,
)
from app.core.config import settings
from app.core.errors import DomainError, ErrorCode, error_payload
from app.core.logging import CorrelationIdMiddleware, configure_logging, current_correlation_id, log_event


def _serialize_validation_errors(errors: list[dict[str, Any]]) -> list[dict[str, Any]]:
    serialized: list[dict[str, Any]] = []
    for error in errors:
        item = dict(error)
        context = item.get("ctx")
        if context:
            item["ctx"] = {key: str(value) for key, value in context.items()}
        serialized.append(item)
    return serialized


def create_app() -> FastAPI:
    configure_logging(logging.DEBUG if settings.debug else logging.INFO)
    app = FastAPI(
        title="Marks & CO/PO Attainment API",
        version=settings.app_version,
        description="Automated handwritten marks reading and VTU-style attainment calculation.",
        docs_url="/docs" if settings.app_env.lower() == "local" else None,
        redoc_url=None,
    )

    app.add_middleware(CorrelationIdMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(DomainError)
    async def domain_error_handler(_request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=error_payload(exc.code, exc.message, current_correlation_id(), exc.details),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content=error_payload(
                ErrorCode.VALIDATION_ERROR,
                "The request could not be validated.",
                current_correlation_id(),
                {"errors": _serialize_validation_errors(exc.errors())},
            ),
        )

    @app.exception_handler(Exception)
    async def unexpected_error_handler(_request: Request, exc: Exception) -> JSONResponse:
        log_event("UNHANDLED_ERROR", error=str(exc), error_type=type(exc).__name__)
        return JSONResponse(
            status_code=500,
            content=error_payload(
                ErrorCode.INTERNAL_ERROR,
                "An unexpected error occurred.",
                current_correlation_id(),
                {},
            ),
        )

    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(admin_router, prefix="/api/v1")
    app.include_router(teacher_router, prefix="/api/v1")
    app.include_router(student_router, prefix="/api/v1")
    app.include_router(submissions_router, prefix="/api/v1")
    app.include_router(reports_router, prefix="/api/v1")
    app.include_router(system_router)

    @app.get("/")
    def root() -> dict[str, str]:
        return {"name": "Marks & CO/PO Attainment API", "version": settings.app_version}

    return app


app = create_app()

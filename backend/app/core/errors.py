from enum import Enum
from typing import Any


class ErrorCode(str, Enum):
    VALIDATION_ERROR = "VALIDATION_ERROR"
    UNAUTHENTICATED = "UNAUTHENTICATED"
    TOKEN_EXPIRED = "TOKEN_EXPIRED"
    FORBIDDEN_ROLE = "FORBIDDEN_ROLE"
    FORBIDDEN_OBJECT = "FORBIDDEN_OBJECT"
    NOT_FOUND = "NOT_FOUND"
    DUPLICATE_ACCEPTED = "DUPLICATE_ACCEPTED"
    CALCULATION_BLOCKED_MISSING_SEE = "CALCULATION_BLOCKED_MISSING_SEE"
    CALCULATION_BLOCKED_MISSING_CES = "CALCULATION_BLOCKED_MISSING_CES"
    EXAM_NOT_PUBLISHED = "EXAM_NOT_PUBLISHED"
    FILE_TOO_LARGE = "FILE_TOO_LARGE"
    UNSUPPORTED_MEDIA_TYPE = "UNSUPPORTED_MEDIA_TYPE"
    RATE_LIMITED = "RATE_LIMITED"
    QR_MISSING = "QR_MISSING"
    QR_INVALID_SIGNATURE = "QR_INVALID_SIGNATURE"
    QR_EXPIRED = "QR_EXPIRED"
    QR_IDENTITY_MISMATCH = "QR_IDENTITY_MISMATCH"
    QR_REUSED = "QR_REUSED"
    DUPLICATE_IMAGE_HASH = "DUPLICATE_IMAGE_HASH"
    IMAGE_QUALITY_FAILED = "IMAGE_QUALITY_FAILED"
    BOX_DETECTION_FAILED = "BOX_DETECTION_FAILED"
    LOW_CONFIDENCE_DIGIT = "LOW_CONFIDENCE_DIGIT"
    AMBIGUOUS_DIGIT = "AMBIGUOUS_DIGIT"
    MARK_OUT_OF_RANGE = "MARK_OUT_OF_RANGE"
    INTERNAL_ERROR = "INTERNAL_ERROR"


STATUS_BY_CODE: dict[ErrorCode, int] = {
    ErrorCode.VALIDATION_ERROR: 422,
    ErrorCode.UNAUTHENTICATED: 401,
    ErrorCode.TOKEN_EXPIRED: 401,
    ErrorCode.FORBIDDEN_ROLE: 403,
    ErrorCode.FORBIDDEN_OBJECT: 403,
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.DUPLICATE_ACCEPTED: 409,
    ErrorCode.CALCULATION_BLOCKED_MISSING_SEE: 409,
    ErrorCode.CALCULATION_BLOCKED_MISSING_CES: 409,
    ErrorCode.EXAM_NOT_PUBLISHED: 409,
    ErrorCode.FILE_TOO_LARGE: 413,
    ErrorCode.UNSUPPORTED_MEDIA_TYPE: 415,
    ErrorCode.RATE_LIMITED: 429,
    ErrorCode.QR_MISSING: 400,
    ErrorCode.QR_INVALID_SIGNATURE: 422,
    ErrorCode.QR_EXPIRED: 422,
    ErrorCode.QR_IDENTITY_MISMATCH: 422,
    ErrorCode.QR_REUSED: 422,
    ErrorCode.DUPLICATE_IMAGE_HASH: 409,
    ErrorCode.IMAGE_QUALITY_FAILED: 422,
    ErrorCode.BOX_DETECTION_FAILED: 422,
    ErrorCode.LOW_CONFIDENCE_DIGIT: 422,
    ErrorCode.AMBIGUOUS_DIGIT: 422,
    ErrorCode.MARK_OUT_OF_RANGE: 422,
    ErrorCode.INTERNAL_ERROR: 500,
}

MESSAGE_BY_CODE: dict[ErrorCode, str] = {
    ErrorCode.VALIDATION_ERROR: "The request could not be validated.",
    ErrorCode.UNAUTHENTICATED: "Authentication is required.",
    ErrorCode.TOKEN_EXPIRED: "The token has expired.",
    ErrorCode.FORBIDDEN_ROLE: "Your role cannot perform this action.",
    ErrorCode.FORBIDDEN_OBJECT: "You do not have access to this record.",
    ErrorCode.NOT_FOUND: "The requested record was not found.",
    ErrorCode.DUPLICATE_ACCEPTED: "An accepted submission already exists for this exam.",
    ErrorCode.CALCULATION_BLOCKED_MISSING_SEE: "SEE marks are missing.",
    ErrorCode.CALCULATION_BLOCKED_MISSING_CES: "CES counts are missing.",
    ErrorCode.EXAM_NOT_PUBLISHED: "The exam is not published.",
    ErrorCode.FILE_TOO_LARGE: "The uploaded file is too large.",
    ErrorCode.UNSUPPORTED_MEDIA_TYPE: "Only JPEG, PNG, and WebP images are accepted.",
    ErrorCode.RATE_LIMITED: "Too many requests. Please try again later.",
    ErrorCode.QR_MISSING: "No marksheet QR code was detected.",
    ErrorCode.QR_INVALID_SIGNATURE: "The marksheet QR code is invalid.",
    ErrorCode.QR_EXPIRED: "The marksheet QR code has expired.",
    ErrorCode.QR_IDENTITY_MISMATCH: "This marksheet does not belong to the logged-in student.",
    ErrorCode.QR_REUSED: "This marksheet has already been used.",
    ErrorCode.DUPLICATE_IMAGE_HASH: "This image has already been submitted.",
    ErrorCode.IMAGE_QUALITY_FAILED: "The photo quality is too low to read reliably.",
    ErrorCode.BOX_DETECTION_FAILED: "The digit boxes could not be located.",
    ErrorCode.LOW_CONFIDENCE_DIGIT: "A digit could not be read confidently.",
    ErrorCode.AMBIGUOUS_DIGIT: "A digit is ambiguous and cannot be accepted.",
    ErrorCode.MARK_OUT_OF_RANGE: "A read mark exceeds the maximum marks for its question.",
    ErrorCode.INTERNAL_ERROR: "An unexpected error occurred.",
}


class DomainError(Exception):
    def __init__(
        self,
        code: ErrorCode,
        message: str | None = None,
        *,
        details: dict[str, Any] | None = None,
        status_code: int | None = None,
    ) -> None:
        self.code = code
        self.message = message or MESSAGE_BY_CODE.get(code, "Request failed.")
        self.status_code = status_code or STATUS_BY_CODE.get(code, 500)
        self.details = details or {}
        super().__init__(self.message)


def error_payload(code: ErrorCode, message: str, correlation_id: str | None, details: dict[str, Any] | None) -> dict:
    return {
        "error_code": code.value,
        "message": message,
        "correlation_id": correlation_id,
        "details": details or {},
    }

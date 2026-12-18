# TRD — API Contract

**Related:** [TRD.md](./TRD.md) · [Data Model](./TRD_DATA_MODEL.md) · [Security](./TRD_SECURITY.md)

Runtime source of truth is the generated OpenAPI schema at `/docs`; this document is the design contract. Base path: `/api/v1`.

---

## 1. Conventions

- All bodies and responses are JSON (`application/json`) except upload (`multipart/form-data`) and exports (file download).
- Every request accepts/returns header `X-Correlation-ID`.
- Timestamps are UTC ISO-8601.
- List endpoints use `?page=1&page_size=50` and return `{items, total, page, page_size}`.
- Write endpoints return `201` (create) or `200` (update). Upload returns `202`.
- Errors use the shape in [Architecture §8](./TRD_ARCHITECTURE.md#8-error-model).
- Client-supplied marks are **never** accepted. No endpoint accepts `marks_obtained` from students.

---

## 2. RBAC Matrix

| Endpoint group | student | teacher | admin |
|---|---|---|---|
| `/auth/*` | self | self | self |
| `/admin/*` | ✗ | ✗ | ✓ |
| `/teacher/*` | ✗ | assigned offerings only | ✓ |
| `/student/*` | self only | ✗ | ✓ (read for audit) |
| `/submissions/upload` | ✓ | ✗ | ✗ |
| `/submissions/{id}` | own only | assigned only | ✓ |
| `/reports/*` | ✗ | assigned only | ✓ |
| `/audit-logs` | ✗ | ✗ | ✓ |
| `/health` | ✓ | ✓ | ✓ |

Object-level scoping is enforced in services; role checks alone are not sufficient.

---

## 3. Auth

### `POST /auth/login` — public

```json
{ "email": "student1@college.edu", "password": "••••••••" }
```

```json
{
  "access_token": "...",
  "refresh_token": "...",
  "token_type": "bearer",
  "expires_in": 900,
  "user": { "id": 3, "role": "student", "full_name": "Student One" }
}
```

### `POST /auth/refresh` — public

`{ "refresh_token": "..." }` → new access token; old refresh token revoked (rotation).

### `POST /auth/logout` — authenticated

Revokes refresh token `jti`.

### `GET /auth/me` — authenticated

Returns current user, role, and profile summary.

---

## 4. Admin Setup

| Method | Path | Purpose |
|---|---|---|
| POST | `/admin/programs` | Create program |
| POST | `/admin/program-outcomes` | Create PO/PSO |
| POST | `/admin/subjects` | Create subject |
| POST | `/admin/course-offerings` | Assign teacher + batch/section |
| POST | `/admin/users` | Create user with role |
| POST | `/admin/enrollments` | Enroll student in offering |
| POST | `/admin/course-outcomes` | Create CO |
| PUT | `/admin/co-po-map` | Set mapping level 0–3 |
| POST | `/admin/attainment-config` | Create new config version |
| GET/PUT | `/admin/ocr-model-versions` | List / activate model version |
| GET | `/audit-logs` | Filter by actor, action, entity, date |

Example CO–PO mapping:

```json
{
  "course_offering_id": 1,
  "mappings": [
    { "co_id": 1, "po_id": 1, "level": 3 },
    { "co_id": 1, "po_id": 2, "level": 2 }
  ]
}
```

---

## 5. Teacher Setup and Reports

| Method | Path | Purpose |
|---|---|---|
| POST | `/teacher/exams` | Create CIE-I/II/III exam |
| POST | `/teacher/exams/{id}/questions` | Add question with max marks + CO |
| POST | `/teacher/exams/{id}/publish` | Block if any question lacks CO |
| POST | `/teacher/exams/{id}/generate-templates` | Signed QR templates for enrolled students |
| GET | `/teacher/subjects/{id}/students` | Enrolled students |
| GET | `/teacher/subjects/{id}/submissions` | Status list + rejection codes |
| GET | `/teacher/subjects/{id}/marks` | Class marks table |
| POST | `/teacher/subjects/{id}/see-marks` | Upsert SEE marks (P1 import from file) |
| POST | `/teacher/subjects/{id}/ces-counts` | Upsert CES counts (P1 digital form) |
| POST | `/teacher/subjects/{id}/calculate` | Run calculation engine |
| GET | `/teacher/subjects/{id}/co-attainment` | CO report |
| GET | `/teacher/subjects/{id}/po-attainment` | PO/PSO report |
| GET | `/teacher/subjects/{id}/calculation-runs` | Run history + reasons |
| POST | `/teacher/subjects/{id}/export-excel` | Generate `.xlsx` |
| POST | `/teacher/subjects/{id}/export-pdf` | Generate PDF summary |
| GET | `/exports/{id}/download` | Authorized file download |

`POST /calculate` response:

```json
{
  "calculation_run_id": 12,
  "status": "succeeded",
  "co_count": 6,
  "po_count": 15,
  "warnings": ["CES counts use workbook-exact mode"]
}
```

If SEE or CES inputs are missing: `409` with `error_code: "CALCULATION_BLOCKED_MISSING_SEE"`.

---

## 6. Student Flow

| Method | Path | Purpose |
|---|---|---|
| GET | `/student/exams` | Active exams for enrolled offerings |
| GET | `/student/marksheets/{exam_id}` | Own signed template (PNG/PDF via authorized endpoint) |
| POST | `/submissions/upload` | Upload marksheet photo |
| GET | `/submissions/{id}/status` | Poll processing status |
| GET | `/student/results` | Own accepted marks only |
| GET | `/student/submissions` | Own history with rejection reasons |

### Upload request

`POST /submissions/upload` (`multipart/form-data`):

| Field | Type | Notes |
|---|---|---|
| `exam_id` | form integer | required |
| `file` | file | JPEG/PNG/WebP, ≤10 MB |
| `Idempotency-Key` | header UUID | required for retry safety |

### Upload response (202)

```json
{
  "submission_id": 91,
  "status": "created",
  "message": "Processing started. Poll /submissions/91/status."
}
```

### Status response

```json
{
  "id": 91,
  "status": "accepted",
  "rejection_code": null,
  "confidence": 0.96,
  "total_marks": 38.5,
  "updated_at": "2026-12-16T10:22:31Z"
}
```

Rejected example:

```json
{
  "id": 92,
  "status": "rejected",
  "rejection_code": "QR_IDENTITY_MISMATCH",
  "message": "This marksheet does not belong to the logged-in student."
}
```

`GET /student/results` returns only accepted, calculated results for the authenticated student.

---

## 7. System

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | DB + model status |
| GET | `/docs` | Generated OpenAPI (local only) |

`/health` example:

```json
{ "status": "ok", "db": "ok", "model": "digit-cnn-v1", "version": "1.0" }
```

---

## 8. Error Codes

| Code | HTTP | Meaning |
|---|---|---|
| `VALIDATION_ERROR` | 422 | Request schema invalid |
| `UNAUTHENTICATED` | 401 | Missing/invalid token |
| `TOKEN_EXPIRED` | 401 | Refresh or access expired |
| `FORBIDDEN_ROLE` | 403 | Wrong role |
| `FORBIDDEN_OBJECT` | 403 | Not your student/offering |
| `NOT_FOUND` | 404 | Unknown entity |
| `DUPLICATE_ACCEPTED` | 409 | Accepted record exists |
| `CALCULATION_BLOCKED_MISSING_SEE` | 409 | SEE marks absent |
| `CALCULATION_BLOCKED_MISSING_CES` | 409 | CES counts absent |
| `EXAM_NOT_PUBLISHED` | 409 | Exam still draft |
| `FILE_TOO_LARGE` | 413 | >10 MB |
| `UNSUPPORTED_MEDIA_TYPE` | 415 | Not an allowed image |
| `RATE_LIMITED` | 429 | Too many attempts |
| `QR_MISSING` | 400/422 | No QR detected |
| `QR_INVALID_SIGNATURE` | 422 | HMAC failed |
| `QR_EXPIRED` | 422 | Past expiry |
| `QR_IDENTITY_MISMATCH` | 422 | Student/exam mismatch |
| `QR_REUSED` | 422 | Nonce already used |
| `DUPLICATE_IMAGE_HASH` | 409 | Same image submitted earlier |
| `IMAGE_QUALITY_FAILED` | 422 | Blur/light/crop failure |
| `BOX_DETECTION_FAILED` | 422 | Fiducials/boxes not located |
| `LOW_CONFIDENCE_DIGIT` | 422 | Digit below threshold |
| `AMBIGUOUS_DIGIT` | 422 | Top classes too close |
| `MARK_OUT_OF_RANGE` | 422 | Value exceeds max marks |
| `INTERNAL_ERROR` | 500 | Unexpected; logged with correlation ID |

Student-facing messages are human-readable; `details` never include file paths or model internals.

---

## 9. Frontend API Client Notes

- Store tokens in memory + httpOnly refresh cookie; never in `localStorage`.
- Attach `Authorization: Bearer <access>` and `Idempotency-Key` on upload.
- On `401` from access token, call `/auth/refresh` once, then retry.
- Poll upload status every 2 s until terminal state (`accepted`/`rejected`).
- Render `rejection_code` via a message map; show retry action only for retryable codes.
- Never compute totals in the browser; display server-provided values.

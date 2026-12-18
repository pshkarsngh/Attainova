# Production Readiness — Target, Foundation, Build Order, Gates

**Status:** Planning baseline for the production build  
**Scope:** Backend + deployment foundation; local demo remains supported for development  
**Source of truth for API shape:** [TRD_API.md](./TRD_API.md) (runtime OpenAPI at `/docs` in local mode)

---

## 1. Target Lock

**Locked target: 1000+ concurrent production use.** Design, implement, and gate every milestone against that target. The local demo is **not** the target; it remains available only for development, manual walkthroughs, and fast feedback on a single machine.

- Production: PostgreSQL-backed, Redis-backed, multi-process FastAPI with RQ workers, strict configuration, and load/security acceptance gates.
- Local demo: SQLite/Redis-optional convenience with seed users and placeholder secrets, as documented in [BACKEND_RUNBOOK.md](./BACKEND_RUNBOOK.md). It may use fewer services and relaxed validation, but it must not redefine production behavior.
- No milestone is “done” because it works in the demo. Production-shaped verification is required before release.

---

## 2. Chosen Foundation

| Concern | Production choice | Existing reference |
|---|---|---|
| Database | PostgreSQL 16 with pooled SQLAlchemy sessions | [docker-compose.yml](../docker-compose.yml) (`postgres`), [backend/app/db/session.py](../backend/app/db/session.py) (pre-ping, `pool_size`, `max_overflow`, `pool_timeout`) |
| Cache / coordination | Redis 7 for queue state and rate-limit counters | [docker-compose.yml](../docker-compose.yml) (`redis`), [backend/app/core/queue.py](../backend/app/core/queue.py) |
| Background work | RQ queue; API stays stateless and returns `202` while workers process OCR/export work | [backend/app/core/queue.py](../backend/app/core/queue.py), [backend/app/worker.py](../backend/app/worker.py), [docker-compose.yml](../docker-compose.yml) (`worker`) |
| API runtime | Stateless FastAPI; multiple Uvicorn workers, no in-process user/session state | [backend/Dockerfile](../backend/Dockerfile), [docker-compose.yml](../docker-compose.yml) (`api`, `--workers 2`) |
| Deployment config | Environment-driven `DATABASE_URL`, `REDIS_URL`, `QUEUE_NAME`, secrets, and CORS origins | [docker-compose.yml](../docker-compose.yml), [backend/app/core/config.py](../backend/app/core/config.py) |

**Deployment shape:** run `api` and `worker` as separately scalable services behind a load balancer. Scale `api` for request concurrency and `worker` for backlog; increase `db_pool_size`/`max_overflow` based on measured connection use. Keep uploads/exports in shared storage mounted by both services. Do not rely on local SQLite, in-memory state, or in-process background tasks for the 1000+ target.

---

## 3. Baseline Protections

Legend: **Implemented** = present in current code; **Partial** = helper/config exists but enforcement/coverage is incomplete; **Pending** = required before production release.

| Protection | Status | Evidence / required action |
|---|---|---|
| Redis-backed rate limiting | **Implemented (baseline)** | [backend/app/core/rate_limit.py](../backend/app/core/rate_limit.py) uses Redis `INCR`/`EXPIRE`, fails open only in `local`/`test`, and fails closed otherwise. Applied to `POST /api/v1/auth/login` (10/IP/min and 5/email/min) and `/auth/refresh` (30/IP/min) in [backend/app/api/v1/routers/auth.py](../backend/app/api/v1/routers/auth.py). Upload and other abuse-prone endpoints still need limits per [TRD_SECURITY.md](./TRD_SECURITY.md#7-file-handling). |
| Login lockout / backoff | **Pending** | Current behavior is fixed-window throttling plus audited failures; no per-account progressive backoff or temporary lockout exists. Implement bounded, non-permanent backoff keyed by normalized email and IP, with audit events, to avoid permanent denial of service. |
| Secure secrets / env | **Partial** | Env-based settings and placeholder rejection for non-local environments exist in [backend/app/core/config.py](../backend/app/core/config.py); production `APP_ENV` is set in [docker-compose.yml](../docker-compose.yml). Placeholder `JWT_SECRET`/`QR_SIGNING_SECRET` values in compose must be replaced from a secret manager before release; `QR_SIGNING_SECRET` rotation support is designed but not implemented. |
| Strict CORS | **Partial** | [backend/app/main.py](../backend/app/main.py) restricts `allow_origins` to `settings.cors_origin_list`, but `allow_methods` and `allow_headers` are `*` and production compose still lists `http://localhost:5173`. Set exact production origins and explicit methods/headers (`GET`, `POST`, `Authorization`, `Content-Type`, `Idempotency-Key`, `X-Correlation-ID`). |
| Audit logging on sensitive actions | **Partial** | Append-only `audit_logs` model exists ([backend/app/models/system.py](../backend/app/models/system.py)); [backend/app/services/audit.py](../backend/app/services/audit.py) writes actor, role, action, entity, IP, user agent, and correlation ID. Login success/failure, refresh, and logout are audited ([backend/app/services/auth.py](../backend/app/services/auth.py)). Admin/teacher actions, upload decisions, calculation runs, exports, config changes, and model activation still must be audited per [TRD_SECURITY.md](./TRD_SECURITY.md#8-audit-design); `GET /audit-logs` is specified but not implemented. |

Additional implemented baseline: Argon2id password hashing, JWT issuance/validation with issuer/audience/`jti`, refresh rotation/revocation, httpOnly refresh cookie, correlation ID middleware, stable domain error codes, and a partial-unique index allowing only one accepted submission per student/exam. These are foundations, not release gates by themselves.

---

## 4. MVP Build Order

Build strictly in this order. Each step must have its tests passing before the next begins. Endpoint names and payloads follow [TRD_API.md](./TRD_API.md).

### 1. Auth/RBAC + exam/template setup

- Complete `POST/GET/PUT` admin setup from [TRD_API.md §4](./TRD_API.md#4-admin-setup): `/admin/programs`, `/admin/program-outcomes`, `/admin/subjects`, `/admin/course-offerings`, `/admin/users`, `/admin/enrollments`, `/admin/course-outcomes`, `/admin/co-po-map`, `/admin/attainment-config`, `/admin/ocr-model-versions`, and read-only `/audit-logs`.
- Implement teacher flow from [TRD_API.md §5](./TRD_API.md#5-teacher-setup-and-reports): `POST /teacher/exams`, `POST /teacher/exams/{id}/questions`, `POST /teacher/exams/{id}/publish` (block when a question lacks CO), and `POST /teacher/exams/{id}/generate-templates`.
- Enforce role checks plus object-level scoping (student owns record; teacher owns offering) on every endpoint.
- Milestone: RBAC/IDOR security tests pass; a teacher cannot publish an incomplete exam; templates contain signed QR metadata only.

### 2. Upload/QR validation (atomic)

- Implement `GET /student/exams`, `GET /student/marksheets/{exam_id}` (authorized download), `POST /submissions/upload` (`multipart/form-data`, `exam_id`, file, `Idempotency-Key`), and `GET /submissions/{id}/status`.
- Validate in the order defined in [TRD_SECURITY.md §5](./TRD_SECURITY.md#5-validation-order-fail-closed): student role, exam/enrollment, MIME/magic bytes/size, QR present, HMAC, expiry, identity, nonce reuse, duplicate accepted, image hash, quality, box detection, confidence, range, then single transaction.
- Persist `submission_id`, status `created`, `rejection_code`, image hash/path, and idempotency key atomically; enqueue OCR only after the request transaction commits via `enqueue_job("app.tasks.ocr.process_submission", submission_id)` ([backend/app/core/queue.py](../backend/app/core/queue.py)).
- Milestone: cross-student upload, forged/expired/reused QR, duplicate image, and duplicate accepted tests pass; retries with the same idempotency key do not create a second submission.

### 3. OCR worker

- Replace the placeholder in [backend/app/tasks/ocr.py](../backend/app/tasks/ocr.py) with the real worker pipeline: load submission, re-validate QR/ownership, quality/fiducial checks, template box coordinates, active model inference, per-digit confidence/ambiguity checks, max-mark checks, and persistence of question marks.
- Use [backend/app/worker.py](../backend/app/worker.py) and the `worker` service in [docker-compose.yml](../docker-compose.yml). Record `model_version_id` and confidence per digit/question; reject with stable codes from [TRD_API.md §8](./TRD_API.md#8-error-codes) rather than guessing.
- Milestone: synthetic/real crop inference tests, low-confidence rejection, and worker retry/idempotency tests pass; a failed job never leaves a partially accepted submission.

### 4. Calculation engine

- Implement pure calculation functions for CIE-I/II/III totals, per-CO obtained/max/percent, formative/summative/indirect attainment, direct/final CO, PO/PSO mapping, and averages exactly as specified in [PRD_FORMULAS.md](./PRD_FORMULAS.md).
- Wire `POST /teacher/subjects/{id}/see-marks`, `/ces-counts`, `/calculate`, and `GET /calculation-runs` from [TRD_API.md §5](./TRD_API.md#5-teacher-setup-and-reports). Missing SEE/CES inputs return `409 CALCULATION_BLOCKED_*`; never substitute zero silently. Store config version and input snapshot for reproducibility.
- Milestone: parity fixtures against [PRD_FORMULAS.md](./PRD_FORMULAS.md) and the source workbook pass; recalculation is deterministic and idempotent.

### 5. Exports

- Implement `POST /teacher/subjects/{id}/export-excel`, `POST /teacher/subjects/{id}/export-pdf`, and `GET /exports/{id}/download`; generate asynchronously through the RQ queue when work exceeds request budget.
- Preserve workbook sheet names/order and cell mapping from the source workbook; write computed values, include student marks/CO/PO/averages, and audit `EXPORT_GENERATED`.
- Milestone: export structure diff test passes; generated `.xlsx` opens without repair warnings; download is authorized and object-scoped.

### 6. Tests and load test

- Extend [backend/app/tests](../backend/app/tests) beyond the current auth/security coverage to all endpoints above: happy path, rejection path, RBAC/IDOR, migration, OCR, calculation parity, and export structure.
- Run a production-shaped load test against `docker compose up --build` (not the local demo) at the 1000+ concurrent target, covering login, upload/status polling, worker backlog, DB pool saturation, and export generation.
- Milestone: full test suite, security checks, and the 1000+ load report pass with no P0 defect.

---

## 5. Acceptance Gates

All gates are mandatory; no gate may be waived for schedule.

| Gate | Requirement | Verification |
|---|---|---|
| No wrong-student acceptance | Every accepted submission belongs to the authenticated student and the exam in the signed QR. | Security test: Student A uploads Student B’s QR → `422 QR_IDENTITY_MISMATCH` and status is never `accepted`. Add API/IDOR tests for `/submissions/{id}` and `/student/*`. Scan audit rows for `SUBMISSION_ACCEPTED` with actor/student mismatch. |
| No duplicate accepted submission | A student can have at most one accepted submission per exam, including retries and concurrent requests. | Test: two uploads with different images → second terminal state `409 DUPLICATE_ACCEPTED` or `DUPLICATE_IMAGE_HASH`; DB constraint test in [backend/app/tests/test_security.py](../backend/app/tests/test_security.py) already covers the partial unique index. Load test: concurrent duplicate uploads for the same student/exam yield exactly one accepted row; idempotency-key replay yields one row. |
| OCR fail-closed | Missing, invalid, expired, mismatched, or reused QR and low-quality/low-confidence/ambiguous/out-of-range readings are rejected; no guessed marks and no partial acceptance. | Unit/security tests for `QR_MISSING`, `QR_INVALID_SIGNATURE`, `QR_EXPIRED`, `QR_IDENTITY_MISMATCH`, `QR_REUSED`, `IMAGE_QUALITY_FAILED`, `BOX_DETECTION_FAILED`, `LOW_CONFIDENCE_DIGIT`, `AMBIGUOUS_DIGIT`, and `MARK_OUT_OF_RANGE`; worker transaction test asserts no `question_marks` row exists after rejection. |
| Formula parity | Calculated values match `D:\1BCS302-OOPJ.xlsx` exactly for tested rows, including `ROUNDUP`, level bands, 50/50 direct, 90/10 final, CES workbook-exact mode, and the documented `F14` default. | Parity unit tests using workbook-derived fixtures from [PRD_FORMULAS.md](./PRD_FORMULAS.md); export diff test confirms report values/cells; calculation-run snapshot shows inputs and config version used. |

**Release command set (from repo root):**

```powershell
docker compose up --build
cd backend
python -m pytest
```

Run load and security checks against the compose stack using production-shaped env values (real secrets, exact CORS origins, PostgreSQL, Redis, RQ workers). The local SQLite demo may be used for development only and does not satisfy these gates.

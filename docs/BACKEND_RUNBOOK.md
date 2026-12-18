# Backend Runbook — M1 Scaffold

**Related:** [TRD_ARCHITECTURE.md](./TRD_ARCHITECTURE.md) · [TRD_DATA_MODEL.md](./TRD_DATA_MODEL.md) · [TRD_API.md](./TRD_API.md)

This runbook lives in `docs/` so all markdown remains in one place ([ADR-012](./ARCHITECTURE_DECISIONS.md#adr-012-single-repo-docs-folder)). The backend folder itself has no `.md` files.

---

## 1. Local setup

Run from `D:\Code\College Project\backend`:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
```

Copy `.env.example` to `.env` if you want to override defaults. Placeholder JWT/QR secrets are allowed only with `APP_ENV=local` or `test`.

---

## 2. Database

```powershell
python -m alembic upgrade head
python -m app.db.seed
```

The seed is idempotent. It creates two teachers, two students, two course offerings, CO/PO mappings, an active attainment config, a published CIE-I exam, and a stub OCR model version.

Generate a migration after model changes:

```powershell
python -m alembic revision --autogenerate -m "describe change"
python -m alembic upgrade head
```

---

## 3. Run and verify

```powershell
uvicorn app.main:app --reload --port 8000
```

Open:

- `http://localhost:8000/docs` — generated OpenAPI (local only)
- `http://localhost:8000/health` — DB + model status
- `http://localhost:8000/` — service name/version

---

## 4. Demo accounts

| Role | Email | Password |
|---|---|---|
| Admin | `admin@college.edu` | `Admin@12345` |
| Teacher A | `teacher1@college.edu` | `Teacher@12345` |
| Teacher B | `teacher2@college.edu` | `Teacher@12345` |
| Student A | `student1@college.edu` | `Student@12345` |
| Student B | `student2@college.edu` | `Student@12345` |

These are local demo credentials only. Production must create real accounts through the admin API and real secrets via environment variables.

---

## 5. Auth endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/v1/auth/login` | Email/password login; returns access token + refresh token and sets httpOnly refresh cookie |
| POST | `/api/v1/auth/refresh` | Rotates refresh token; old `jti` is revoked |
| POST | `/api/v1/auth/logout` | Revokes refresh token and clears cookie |
| GET | `/api/v1/auth/me` | Current user + role + profile summary |

Send access tokens as `Authorization: Bearer <token>`. Every response includes `X-Correlation-ID`.

---

## 6. Tests

```powershell
python -m pytest
```

Current M1 coverage:

- health + correlation ID
- login success/failure
- JWT authentication and forged-token rejection
- refresh rotation and replay rejection
- RBAC dependency denial
- signed QR round-trip, tamper, and expiry
- one-accepted-submission database constraint
- failure auditing

---

## 7. Storage and backup

MVP backup unit:

```text
backend/data/app.db
backend/storage/
backend/models/
```

Copy them together. SQLite uses WAL mode, so include `app.db-wal` and `app.db-shm` if copying while the server is running, or stop the server first.

---

## 8. Production foundation (PostgreSQL + Redis + worker queue)

For 1000+ concurrent users, run the API with PostgreSQL and Redis, and process OCR/exports in a worker.

Local Docker stack (from repo root):

```powershell
docker compose up --build
```

Services:
- `postgres` — primary database
- `redis` — queue/rate-limit backing store
- `api` — FastAPI app (`uvicorn`)
- `worker` — RQ worker (`python -m app.worker`)

Before real use, replace `JWT_SECRET` and `QR_SIGNING_SECRET` in environment/compose config.

## 9. MVP production flow endpoints

The production build now includes the first end-to-end flow:

- `POST /api/v1/admin/programs`, `/subjects`, `/users`, `/course-offerings`, `/enrollments`, `/course-outcomes`, `/program-outcomes`, `/co-po-map`, `/attainment-config`
- `POST /api/v1/teacher/exams`, `/teacher/exams/{id}/questions`, `/teacher/exams/{id}/publish`, `/teacher/exams/{id}/generate-templates`
- `GET /api/v1/student/exams`, `/student/marksheets/{exam_id}`
- `POST /api/v1/submissions/upload` with `Idempotency-Key`
- `GET /api/v1/submissions/{id}/status`
- `GET /api/v1/teacher/subjects/{id}/marks`, `/calculation-runs`, `POST /export-excel`

OCR processing is handled by the RQ worker task `app.tasks.ocr.process_submission`. The worker fails closed when the model artifact is unavailable or confidence is low.

## 10. What is not implemented yet

- Full student result/dashboard endpoints
- Full calculation-run API that writes all CO/PO attainment tables
- PDF export and reference-workbook exact export layout
- React frontend
- Model training/activation UI and checksum enforcement in OCR worker
- Load-test harness committed to the repo

These are the next M2/M3 items per [ARCHITECTURE.md](./ARCHITECTURE.md) and [TRD_API.md](./TRD_API.md).

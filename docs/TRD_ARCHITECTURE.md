# TRD — Architecture and Design Views

**Related:** [TRD.md](./TRD.md) · [Data Model](./TRD_DATA_MODEL.md) · [API](./TRD_API.md) · [Security](./TRD_SECURITY.md) · [OCR/ML](./TRD_OCR_ML.md)

This file records the **solution design** for the technical requirements. It uses the IEEE 1016-style viewpoints: context, composition, logical, information, interface, interaction, state dynamics, algorithm, and resource.

---

## 1. Viewpoint Map

| Viewpoint | Where covered |
|---|---|
| Context | [TRD.md §3](./TRD.md#3-system-context) |
| Composition | This file §3–4 |
| Logical | [TRD_DATA_MODEL.md](./TRD_DATA_MODEL.md) |
| Dependency | This file §3 (arrows) |
| Information | [TRD_DATA_MODEL.md](./TRD_DATA_MODEL.md) |
| Interface | [TRD_API.md](./TRD_API.md) |
| Interaction | This file §5–6, [TRD_OCR_ML.md](./TRD_OCR_ML.md#4-inference-pipeline) |
| State dynamics | This file §6 |
| Algorithm | [TRD_OCR_ML.md](./TRD_OCR_ML.md#5-model) + [PRD_FORMULAS.md](./PRD_FORMULAS.md) |
| Resource | This file §10–12 |

---

## 2. Layering Rules

```text
Router (HTTP)  →  Service (use case)  →  Repository (query)  →  Model (table)
       ↑                  ↑                     ↑
   Pydantic          Domain errors         SQLAlchemy 2.x
   schemas            + audit             typed queries
```

Rules:

1. Routers contain **no business logic**; they call one service method.
2. Services never read `Request` or `Response` objects; they accept plain typed inputs.
3. Repositories are the only place with SQLAlchemy queries; no query in routers/services.
4. Calculation and OCR services are pure/framework-independent where practical.
5. Cross-cutting concerns (auth, audit, errors) are dependencies/middleware, not copied code.

---

## 3. Component Diagram

```text
                         ┌────────────── React SPA ──────────────┐
                         │ auth | student | teacher | admin UI   │
                         └──────────────┬───────────────────────┘
                                        │ HTTPS / JSON / JWT
┌───────────────────────────────────────▼───────────────────────────────────────┐
│ FastAPI app                                                                    │
│  middleware: correlation-id, CORS, error handler, rate limit                   │
│  deps: get_db, get_current_user, require_roles, scoped_offering                 │
├───────────────┬───────────────┬───────────────┬───────────────┬────────────────┤
│ auth service  │ academics svc │ exam/template │ submission svc│ report service │
└───────┬───────┴───────┬───────┴───────┬───────┴───────┬───────┴────────┬─────────┘
        │               │               │               │                │
┌───────▼───────┐ ┌─────▼───────┐ ┌─────▼───────┐ ┌─────▼───────┐ ┌──────▼───────┐
│ repositories  │ │ repositories│ │ repositories│ │ repositories│ │ repositories │
└───────┬───────┘ └─────┬───────┘ └─────┬───────┘ └─────┬───────┘ └──────┬───────┘
        └───────────────┴───────────────┴───────────────┴────────────────┘
                                        │
                    ┌───────────────────▼───────────────────┐
                    │ SQLAlchemy engine (SQLite WAL / PG)    │
                    └───────────────────┬───────────────────┘
                                        │
     ┌──────────────────┬────────────────┼────────────────┬──────────────────┐
     ▼                  ▼                ▼                ▼                  ▼
 uploads/         OCR worker        calculation      reports/          audit_logs
 (hashed names)   OpenCV+PyTorch    engine (pure)    xlsx/pdf          (append-only)
```

Service dependency direction (no cycles):

```text
submission → template → exam → academics
submission → ocr → model registry
submission → calculation → attainment_config
report → calculation results (never recalculates from scratch)
everything → audit
```

---

## 4. Repository Layout

```text
D:\Code\College Project\
├─ docs/                          # all .md files (PRD, TRD, requirements)
├─ backend/
│  ├─ app/
│  │  ├─ main.py                  # app factory, middleware, routers
│  │  ├─ core/
│  │  │  ├─ config.py             # Pydantic Settings
│  │  │  ├─ security.py           # JWT, password hashing, QR HMAC
│  │  │  ├─ errors.py             # DomainError + error codes
│  │  │  ├─ deps.py               # get_db, auth, RBAC, scoping
│  │  │  └─ logging.py            # correlation ID, JSON logs
│  │  ├─ db/
│  │  │  ├─ base.py               # DeclarativeBase
│  │  │  ├─ session.py            # engine/session, SQLite pragmas
│  │  │  └─ seed.py               # demo admin/teacher/student
│  │  ├─ models/                  # SQLAlchemy tables
│  │  ├─ schemas/                 # Pydantic DTOs
│  │  ├─ repositories/            # data access only
│  │  ├─ services/
│  │  │  ├─ auth.py
│  │  │  ├─ academics.py
│  │  │  ├─ exam.py
│  │  │  ├─ template.py
│  │  │  ├─ submission.py
│  │  │  ├─ ocr.py
│  │  │  ├─ calculation.py
│  │  │  ├─ export.py
│  │  │  └─ audit.py
│  │  ├─ api/v1/routers/
│  │  │  ├─ auth.py
│  │  │  ├─ admin.py
│  │  │  ├─ teacher.py
│  │  │  ├─ student.py
│  │  │  └─ system.py
│  │  ├─ ml/
│  │  │  ├─ preprocess.py
│  │  │  ├─ dataset.py
│  │  │  ├─ model.py
│  │  │  ├─ inference.py
│  │  │  └─ train.py
│  │  ├─ reports/
│  │  │  ├─ cell_map.py           # reference workbook coordinates
│  │  │  ├─ excel.py
│  │  │  └─ pdf.py
│  │  └─ tests/
│  ├─ alembic/                     # migrations
│  ├─ assets/
│  │  ├─ 1BCS302-OOPJ.xlsx         # copied reference workbook
│  │  └─ templates/                # generated marksheet templates
│  ├─ models/                      # versioned .pt weights + metrics.json
│  ├─ storage/
│  │  ├─ uploads/                  # sha256-named source images
│  │  └─ exports/                  # generated xlsx/pdf
│  ├─ data/                        # SQLite DB (gitignored)
│  ├─ .env.example
│  ├─ pyproject.toml
│  └─ README.md
└─ frontend/
   ├─ src/
   │  ├─ app/                      # router, providers, query client
   │  ├─ features/
   │  │  ├─ auth/
   │  │  ├─ student/
   │  │  ├─ teacher/
   │  │  └─ admin/
   │  ├─ components/               # shared UI
   │  ├─ services/api.ts           # typed client, token refresh
   │  └─ types/                    # generated/shared DTO types
   ├─ index.html
   ├─ package.json
   └─ vite.config.ts
```

---

## 5. Request Lifecycle

1. Request arrives → correlation ID middleware assigns/propagates `X-Correlation-ID`.
2. CORS + auth dependency resolve JWT → `current_user` with role.
3. Router validates Pydantic body/query.
4. Router calls exactly one service method.
5. Service applies RBAC/object scoping, domain rules, audit.
6. Repository executes scoped SQLAlchemy query in one transaction.
7. Service returns typed DTO; router returns JSON.
8. `DomainError` → centralized handler → stable `error_code` + HTTP status.
9. Unexpected error → 500 with generic message; full detail only in logs.

---

## 6. State Machines

### 6.1 Submission

```text
CREATED
  ├─(QR/identity/duplicate/quality fail)→ REJECTED(reason_code)
  ├─(OCR confidence/range fail)────────→ REJECTED(reason_code)
  └─(all checks pass)──────────────────→ ACCEPTED
                                           └─→ CALCULATED / BLOCKED
```

Allowed transitions only; repository rejects illegal updates. Student may retry upload only when no accepted record exists.

### 6.2 Calculation run

```text
PENDING → RUNNING → SUCCEEDED
                 └→ BLOCKED(reason_code)   # missing SEE/CES/config
                 └→ FAILED(error)          # unexpected; retryable by admin
```

### 6.3 Export

```text
REQUESTED → GENERATING → READY | FAILED
```

---

## 7. Configuration

`core/config.py` reads `.env` via Pydantic Settings:

| Setting | Default | Purpose |
|---|---|---|
| `APP_ENV` | `local` | Controls docs/CORS strictness |
| `DATABASE_URL` | `sqlite:///./data/app.db` | SQLAlchemy URL |
| `JWT_SECRET`, `JWT_ALGORITHM` | required / `HS256` | Token signing |
| `ACCESS_TOKEN_MINUTES` | `15` | Access expiry |
| `REFRESH_TOKEN_DAYS` | `7` | Refresh expiry |
| `QR_SIGNING_SECRET` | required | HMAC for QR payload |
| `QR_TTL_MINUTES` | `1440` | Template validity |
| `UPLOAD_DIR`, `EXPORT_DIR` | `storage/uploads`, `storage/exports` | File storage |
| `MAX_UPLOAD_MB` | `10` | Upload limit |
| `OCR_MIN_BOX_CONFIDENCE` | `0.90` | Per-digit gate |
| `OCR_MIN_QUESTION_CONFIDENCE` | `0.85` | Aggregated gate |
| `OCR_MODEL_PATH` | `models/active` | Active weights |
| `REPORT_TEMPLATE_PATH` | `assets/1BCS302-OOPJ.xlsx` | Workbook template |
| `CORS_ORIGINS` | `http://localhost:5173` | Frontend origin |

All thresholds used by services come from `Settings` or `attainment_configs`, never literals in business code.

---

## 8. Error Model

```json
{
  "error_code": "QR_IDENTITY_MISMATCH",
  "message": "This marksheet does not belong to the logged-in student.",
  "correlation_id": "7f2c…",
  "details": {}
}
```

| HTTP | Use |
|---|---|
| 400 | Validation / malformed payload |
| 401 | Missing/invalid/expired token |
| 403 | Role or object-level denial |
| 404 | Unknown entity (avoid leaking existence where sensitive) |
| 409 | Duplicate/conflict (accepted submission exists) |
| 413 | File too large |
| 415 | Unsupported media type |
| 422 | Pydantic validation failure |
| 429 | Rate limit |
| 500 | Unexpected; generic message |

Stable error codes are defined in `core/errors.py` and reused in tests and UI translations.

---

## 9. Background Processing

MVP: FastAPI `BackgroundTasks` for OCR + calculation after upload returns `202 Accepted` with `submission_id`; frontend polls `GET /submissions/{id}/status` every 2 s.

Rules:

- Status write happens in its own short transaction.
- Worker uses a fresh DB session; never shares request session.
- Idempotency key from client `Idempotency-Key` header + sha256 prevents duplicate processing.
- Later: swap to Celery/Redis without changing service interfaces.

---

## 10. Storage Layout

```text
storage/uploads/<yyyy>/<mm>/<sha256>.jpg      # original, re-encoded, no EXIF
storage/exports/<subject>/<exam>/<file>.xlsx
backend/models/<version>/model.pt
backend/models/<version>/metrics.json
data/app.db (+ -wal, -shm)
```

Images are never under static root and are served only through authorized endpoints.

---

## 11. Observability

- Middleware adds `X-Correlation-ID` to request and response.
- JSON logs: timestamp, level, correlation_id, user_id, role, action, duration_ms, error_code.
- No passwords, tokens, full marks, or image bytes in logs.
- `/health` returns: `{"status":"ok","db":"ok","model":"active"}`.
- Rejections log reason code + confidence summary, not raw digitGuess arrays in student-facing output.

---

## 12. Deployment (Local First)

```powershell
# backend
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
alembic upgrade head
python -m app.db.seed
uvicorn app.main:app --reload --port 8000

# frontend
cd frontend
npm install
npm run dev        # http://localhost:5173
```

Later: Docker Compose with `api`, `web`, `worker`, `postgres`, `minio`. No change to service contracts.

Backup (MVP): copy `data/app.db`, `storage/`, `backend/models/` together; document restore in `backend/README.md`.

---

## 13. Export Design

- `reports/cell_map.py` holds every reference cell address in one place.
- Exporter loads `assets/1BCS302-OOPJ.xlsx` with `openpyxl`, writes computed values into mapped cells, and saves to `storage/exports/`.
- Formulas are preserved where required; computed values are written so readers without Excel recalculation see correct numbers.
- Known anomalies follow TRD defaults: fill `CO Attainment!F14`, keep CES indirect workbook-exact.
- PDF is a compact summary (student count, CO table, PO table, averages), not a full workbook replica.

---

## 14. Calculation Engine Interface

```python
def calculate_attainment(
    *,
    subject_id: int,
    exam_ids: list[int],
    see_marks: list[SEEMark],
    ces_counts: list[CESCount],
    config: AttainmentConfig,
) -> CalculationResult:
    """Pure function. No DB/HTTP. Raises MissingInputError when inputs are absent."""
```

`CalculationResult` contains `co_student_marks`, `co_attainment`, `po_attainment`, `warnings`, and a frozen input snapshot hash. Services persist the result and record `config_version`, `model_version`, and `correlation_id` in `calculation_runs`.

Exact math: [PRD_FORMULAS.md](./PRD_FORMULAS.md).

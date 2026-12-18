# Technical Requirements Document — Automated College Internal Marks & CO/PO Attainment System

| Field | Value |
|---|---|
| Version | 1.0 |
| Status | Ready for build |
| Last updated | 2026-12-16 |
| Document owner | College project team |
| Product spec | [PRD.md](./PRD.md) |
| Detailed specs | [Architecture](./TRD_ARCHITECTURE.md) · [Data Model](./TRD_DATA_MODEL.md) · [API](./TRD_API.md) · [Security](./TRD_SECURITY.md) · [OCR/ML](./TRD_OCR_ML.md) · [Checklist](./TRD_CHECKLIST.md) |
| Research | [TRD_RESEARCH_NOTES.md](./TRD_RESEARCH_NOTES.md) |

---

## 1. Purpose

The PRD defines **what** the product must do and **why**. This TRD defines **how the system will be built** so the PRD requirements are implementable, testable, and traceable to code.

**Technical one-liner:** Python/FastAPI service + React client + local CNN digit reader + deterministic CO/PO calculation engine + workbook-based exporter.

---

## 2. Technical Principles

| ID | Principle | Consequence |
|---|---|---|
| T-P1 | Server-side truth | Marks, identity checks, and calculations only on the server; client never supplies marks |
| T-P2 | Fail closed | Any missing/invalid input → rejection or blocked calculation, never a guess or silent zero |
| T-P3 | Deterministic calculations | Same inputs + same config version → identical outputs; rules live in DB config |
| T-P4 | Thin frontend | UI renders state; it does not compute attainment |
| T-P5 | Modular boundaries | OCR, calculation, and export are swappable services behind interfaces |
| T-P6 | Traceable by default | Every upload, decision, calculation, and export has an audit record + correlation ID |
| T-P7 | MVP simple, production ready | SQLite/local files now; PostgreSQL/object storage later without changing service APIs |
| T-P8 | Testable spec | Every P0 technical requirement has a unit, API, or integration test |

---

## 3. System Context

```text
Student phone (camera) ─┐
Teacher desktop ────────┼──> React SPA (Vite) ──HTTP/JSON/JWT──> FastAPI
Admin desktop ──────────┘                                          │
                                                                   ├─> PostgreSQL-ready DB (SQLite MVP)
                                                                   ├─> Local upload/image store
                                                                   ├─> OCR worker (OpenCV + PyTorch CNN)
                                                                   ├─> Calculation engine (pure functions)
                                                                   ├─> Report generator (openpyxl + ReportLab)
                                                                   └─> Audit log + model registry
```

External inputs/outputs:

| Direction | Item | Format |
|---|---|---|
| In | Student marksheet photo | JPEG/PNG/WebP, ≤10 MB |
| In | SEE marks | Excel import or API payload (P1 import) |
| In | CES counts | API payload / digital form (P1 form) |
| Reference | College workbook | `D:\1BCS302-OOPJ.xlsx` → copied to `backend/assets/1BCS302-OOPJ.xlsx` |
| Out | Attainment report | `.xlsx` matching reference sheets + PDF summary |
| Out | Status/result JSON | REST API responses |

---

## 4. Technology Decisions

| Area | Choice | Reason | Alternative deferred |
|---|---|---|---|
| Backend language | Python 3.12+ | User requirement; ML ecosystem | — |
| Web framework | FastAPI | Typed APIs, async support, auto OpenAPI | Django REST |
| ORM / migrations | SQLAlchemy 2.x + Alembic | PostgreSQL-ready schema, versioned migrations | Raw SQL |
| Validation | Pydantic v2 | Request/response contracts | Manual dict checks |
| Auth | JWT access + refresh, role claims | Stateless, mobile-friendly | Server sessions |
| Password hashing | Argon2id (bcrypt fallback) | Strong default | PBKDF2 |
| DB (MVP) | SQLite with WAL | Zero-setup local demo | — |
| DB (production) | PostgreSQL | Concurrency, constraints, backups | — |
| Frontend | React + Vite + TypeScript + Tailwind | Fast mobile UI, typed API client | Next.js |
| Image preprocessing | OpenCV | QR decode, perspective, thresholding | Pillow only |
| Digit model | PyTorch CNN, 11 classes | Locally trainable, controllable confidence | Cloud OCR (P2) |
| Excel export | openpyxl | Reads/writes reference workbook layout | xlsxwriter |
| PDF export | ReportLab | Simple deterministic summaries | WeasyPrint |
| Testing | pytest + FastAPI TestClient | API and pure-function tests | Playwright (later E2E) |
| Job model | FastAPI BackgroundTasks for MVP; Celery/Redis later | ≤10 s target avoids queue infra initially | — |
| Config | `.env` + Pydantic Settings | Single source of truth | Hardcoded constants |

---

## 5. Component Responsibilities

| Component | Owns | Does not own |
|---|---|---|
| `api/` | HTTP contracts, auth dependency, input validation | Business rules |
| `services/academics` | Programs, subjects, offerings, enrollments, CO/PO setup | OCR/calculation |
| `services/exam` | Exams, questions, CO mapping, publishing | File parsing |
| `services/template` | Signed QR payload, PDF template, coordinates | Identity decisions |
| `services/submission` | Upload lifecycle, status machine, duplicate checks | Digit inference |
| `services/ocr` | Preprocess, inference, box→marks mapping | Persisting marks |
| `services/calculation` | Pure attainment functions + calculation runs | HTTP/UI |
| `services/export` | Workbook/PDF generation | Recalculating formulas |
| `services/audit` | Append-only event log | Business transactions |
| `ml/` | Model definition, training, inference adapter | DB |
| `reports/` | Workbook templates, cell map, PDF layout | Data access |
| Frontend | Role dashboards, upload, status polling, reports | Mark computation |

Detailed module layout: [TRD_ARCHITECTURE.md](./TRD_ARCHITECTURE.md#4-repository-layout).

---

## 6. Technical Requirements

IDs are stable and referenced by the checklist and tests.

### 6.1 Core Services

| ID | Technical requirement | Priority | Verified by |
|---|---|---|---|
| TR-01 | Layered FastAPI app: routers → services → repositories → models | P0 | Architecture review + API test |
| TR-02 | Alembic migrations for all tables; no runtime `create_all` in production | P0 | Migration test on clean DB |
| TR-03 | Pydantic schemas for every request/response; no raw dict contracts | P0 | OpenAPI check |
| TR-04 | Typed config loaded once via `Settings`; all thresholds configurable | P0 | Config unit test |
| TR-05 | Domain errors mapped to stable HTTP codes + machine-readable `error_code` | P0 | API error tests |

### 6.2 Data and Identity

| ID | Technical requirement | Priority | Verified by |
|---|---|---|---|
| TR-06 | Unique constraints: user email, roll number, one accepted submission per (student, exam) | P0 | Constraint test |
| TR-07 | Foreign keys + indexes on all lookup and filter columns | P0 | Schema test |
| TR-08 | All academic config versioned; calculation stores `config_version` and `model_version` | P0 | DB assertion |
| TR-09 | Soft-delete only for users/subjects; marks and audit rows are append-only | P0 | Repository test |

### 6.3 Upload and OCR

| ID | Technical requirement | Priority | Verified by |
|---|---|---|---|
| TR-10 | Upload endpoint validates MIME, size, dimensions, and stores SHA-256 | P0 | Upload validation tests |
| TR-11 | QR verified before OCR: signature, expiry, student/exam match, template nonce | P0 | Fraud test suite |
| TR-12 | Fixed-box coordinates loaded from `template_versions`; homography from fiducials | P0 | Synthetic image test |
| TR-13 | CNN outputs `0-9` + `empty` with softmax confidence per box | P0 | Model test |
| TR-14 | Confidence + range rules reject rather than guess; reason code persisted | P0 | Rejection tests |
| TR-15 | Processing is idempotent via idempotency key; retries do not double-insert marks | P0 | Retry test |

### 6.4 Calculation and Export

| ID | Technical requirement | Priority | Verified by |
|---|---|---|---|
| TR-16 | Calculation engine is pure Python, framework-independent, uses `Decimal` | P0 | Parity unit tests |
| TR-17 | Excel `ROUNDUP(x,2)` emulated as `ceil(x*100)/100` for non-negative values | P0 | Parity fixtures |
| TR-18 | Missing SEE/CES inputs set calculation status `BLOCKED` with reason | P0 | Blocked-path test |
| TR-19 | Exporter copies reference workbook structure and writes computed values | P0 | Workbook diff test |
| TR-20 | Exports are stored on disk and registered in `exports` table | P0 | Export API test |

### 6.5 Security and Operations

| ID | Technical requirement | Priority | Verified by |
|---|---|---|---|
| TR-21 | JWT signed with HS256; expiry, issuer, audience, and `jti` validated | P0 | Auth tests |
| TR-22 | RBAC dependency enforced on every router; object-level checks in services | P0 | Cross-role tests |
| TR-23 | Signed time-bound QR using HMAC-SHA256 server secret | P0 | Forgery tests |
| TR-24 | Uploaded images stored outside static root; no direct public URL | P0 | Storage test |
| TR-25 | Audit log includes actor, action, entity, details, IP, correlation ID | P0 | Audit test |
| TR-26 | `/health` reports DB and model availability | P0 | Smoke test |
| TR-27 | Structured logs with correlation ID; no secrets or full marks in logs | P1 | Log test |
| TR-28 | Local backups for DB + uploads; documented restore steps | P1 | Restore drill |

---

## 7. Non-Functional Technical Requirements

| Category | Target |
|---|---|
| Processing time | ≤10 s median per upload on demo hardware; OCR inference ≤1 s |
| API latency | ≤300 ms for read endpoints (p95, local) |
| Accuracy | ≥98% clean template digits; ≥95% normal mobile photos |
| Wrong-student acceptance | 0 in test set |
| Duplicate acceptance | 0 in test set |
| Calculation parity | 100% against workbook sample rows |
| Export size | Class of ~200 students completes without timeout |
| Availability | Local demo; single process acceptable |
| Compatibility | Mobile Chrome/Safari; desktop Chrome/Edge/Firefox |
| Security | No client-side-only control; all checks server-side |
| Maintainability | Calculation rules in `attainment_configs`, not in code constants |
| Observability | Every request has `X-Correlation-ID`; every rejection has a reason code |

---

## 8. Key Technical Flows

### 8.1 Submission Pipeline

```text
POST /submissions/upload
  → auth + role check
  → file validation + sha256
  → QR decode + HMAC verify + expiry + identity match
  → duplicate image hash / accepted-record check
  → image quality check
  → perspective normalize + box crop
  → CNN inference + confidence aggregation
  → range validation + rejection decision
  → transaction: submission + question_marks + ocr_predictions
  → calculation engine run
  → status = ACCEPTED or REJECTED(+reason_code)
  → audit events
```

### 8.2 Calculation Pipeline

```text
accepted question_marks
  → CIE total rules per exam type
  → per-student CO obtained/max/percent
  → class formative attainment + level
  → summative attainment + level (from SEE marks)
  → indirect attainment + level (from CES counts)
  → CO direct/final
  → PO/PSO mapping contribution → direct/indirect/final
  → persist co_attainment + po_attainment + calculation_runs
  → exporter consumes stored results
```

Exact formulas: [PRD_FORMULAS.md](./PRD_FORMULAS.md).

---

## 9. Technical Risks

| Risk | Impact | Technical mitigation |
|---|---|---|
| OCR confidence too optimistic | Wrong marks accepted | Temperature/calibration check, per-box threshold, second-class gap rule, reject path |
| Reference workbook anomalies | Export mismatch | Cell map isolated in `reports/cell_map.py`; parity test; documented F14/CES defaults |
| SQLite write contention | Failed uploads | WAL mode, short transactions, single-writer pipeline; PostgreSQL migration path |
| Workbook formulas overwritten by openpyxl | Broken report | Write values, not formulas; keep template pristine; diff test |
| Cross-teacher data leak | Privacy breach | Object-level scoping in every repository query; tests with two teachers |
| QR secret leaked | Forgery | Secret from env, rotation support, no secret in logs/frontend |
| Missing SEE/CES data | Incomplete report | `BLOCKED` status with explicit reason; no zero substitution |

---

## 10. Delivery Plan (Technical)

| Milestone | Technical deliverable | TR coverage |
|---|---|---|
| M1 | FastAPI skeleton, config, DB, Alembic, auth/RBAC, health | TR-01…05, TR-21, TR-22, TR-26 |
| M2 | Academic/exam/template APIs + data model | TR-06…09, TR-23 |
| M3 | OCR pipeline + model training harness | TR-10…14 |
| M4 | Submission lifecycle + idempotency + audit | TR-15, TR-24, TR-25 |
| M5 | Calculation engine + workbook/PDF exporter | TR-16…20 |
| M6 | Hardening, tests, backups, local deployment | TR-27, TR-28 + all P0 gates |

---

## 11. Open Technical Decisions

| Item | Default | Revisit when |
|---|---|---|
| Job processing | In-process background task | Processing >10 s or >50 concurrent uploads |
| QR secret | Single `QR_SIGNING_SECRET` env var | Multi-college tenancy → per-issuer keys |
| Report template source | Copy of `D:\1BCS302-OOPJ.xlsx` in `backend/assets/` | College supplies official blank template |
| CES weighting | Workbook-exact default; weighted mode behind config | College confirms corrected formula |
| `CO Attainment!F14` | Fill formula like F9:F13 | College wants blank preserved |
| Auth tokens | Access 15 min, refresh 7 days | College SSO policy |
| Database | SQLite WAL | Hosting/concurrency needs |

---

## 12. Definition of Technically Done

1. TR ID implemented and linked in commit/PR description.
2. Unit/API test added for happy path and rejection path.
3. Migration included if schema changed.
4. Audit event written if the action is in scope.
5. RBAC and object-level scoping verified.
6. [TRD_CHECKLIST.md](./TRD_CHECKLIST.md) passes.
7. Related docs updated.

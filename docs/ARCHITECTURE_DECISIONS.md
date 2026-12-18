# Architecture Decision Records (ADRs)

**Related:** [ARCHITECTURE.md](./ARCHITECTURE.md) · [TRD.md](./TRD.md) · [Checklist](./ARCHITECTURE_CHECKLIST.md#4-adr-review)

Format: Context → Decision → Alternatives → Consequences → Compliance check. Accepted ADRs are immutable; a changed decision gets a new ADR that supersedes the old one.

---

## Decision Index

| ADR | Title | Status |
|---|---|---|
| 001 | Python/FastAPI + React/Vite | Accepted |
| 002 | SQLite now, PostgreSQL later | Accepted |
| 003 | Controlled template over free handwriting | Accepted |
| 004 | Local CNN first, cloud OCR later | Accepted |
| 005 | Signed QR + fail-closed validation | Accepted |
| 006 | In-process tasks now, queue later | Accepted |
| 007 | Pure calculation engine + config in database | Accepted |
| 008 | Reference workbook as export template | Accepted |
| 009 | JWT access + refresh cookie | Accepted |
| 010 | Append-only audit log | Accepted |
| 011 | One active model version | Accepted |
| 012 | Single repo, all docs in `docs/` | Accepted |

---

<a id="adr-001-python-fastapi--react-vite"></a>
## ADR-001: Python/FastAPI + React/Vite

- **Status:** Accepted
- **Date:** 2026-12-16
- **Context:** Backend must be Python; app must be web-based and mobile-friendly for camera upload. Team is learning the stack and needs fast local iteration plus generated API docs.
- **Decision:** Build a FastAPI backend with Pydantic schemas and a React + Vite + TypeScript + Tailwind SPA.
- **Alternatives:** Django REST (heavier, slower to iterate); server-rendered templates (poor mobile camera UX); Angular (more boilerplate).
- **Consequences:**
  - Positive: typed OpenAPI contract, quick development, strong mobile UI story, large tutorial ecosystem for learning.
  - Negative: two processes locally; async background work needs explicit design (ADR-006).
- **Compliance check:** `backend/app/main.py` exposes OpenAPI; frontend uses a typed API client; no server-rendered mark entry screens.

<a id="adr-002-sqlite-now-postgresql-later"></a>
## ADR-002: SQLite now, PostgreSQL later

- **Status:** Accepted
- **Date:** 2026-12-16
- **Context:** Local demo first, no infrastructure team, but multi-teacher concurrency is a requirement. Schema must not be rewritten later.
- **Decision:** Use SQLite in WAL mode for MVP behind SQLAlchemy repositories; keep models PostgreSQL-compatible and switch `DATABASE_URL` later.
- **Alternatives:** PostgreSQL from day one (setup overhead for demo); raw SQL (harder migration); in-memory store (not durable).
- **Consequences:**
  - Positive: zero-setup demo; migrations still work; easy backups (copy DB + storage).
  - Negative: single-writer limits; no network DB for multi-host deployment.
- **Trigger to revisit:** More than ~50 concurrent uploads, multi-process deployment, or hosting requirement.
- **Compliance check:** No SQLite-only column types in models; repositories contain all queries; migration test passes on clean DB.

<a id="adr-003-controlled-template-over-free-handwriting"></a>
## ADR-003: Controlled template over free handwriting

- **Status:** Accepted
- **Date:** 2026-12-16
- **Context:** Marks are handwritten today. Free-form reading is unreliable, and users requested no manual entry or review in the normal flow.
- **Decision:** Generate a fixed-box marksheet template with QR, fiducials, and per-question digit boxes; read only those boxes.
- **Alternatives:** Free-form handwriting OCR (low accuracy); manual teacher entry (rejected by user); cloud document AI (cost, privacy, less control).
- **Consequences:**
  - Positive: high accuracy, deterministic box→question mapping, reject instead of guess is practical.
  - Negative: requires printing/generating templates and student instruction; sheet damage breaks reading.
- **Compliance check:** `template_versions` stores coordinate map; OCR reads boxes by normalized coordinates; no free-form text field is parsed as marks.

<a id="adr-004-local-cnn-first-cloud-ocr-later"></a>
## ADR-004: Local CNN first, cloud OCR later

- **Status:** Accepted
- **Date:** 2026-12-16
- **Context:** User wants to learn/train the model; data is sensitive; local demo must work offline.
- **Decision:** Train a local 11-class PyTorch CNN (0–9 + empty) on MNIST/EMNIST + own template crops; keep an OCR adapter interface for a future cloud fallback.
- **Alternatives:** Tesseract only (weak on handwriting); cloud OCR first (cost/privacy, no learning); pure template matching (brittle).
- **Consequences:**
  - Positive: full control, versioning, confidence calibration, learning outcome.
  - Negative: dataset collection and training effort; accuracy gate must be measured before activation.
- **Trigger to revisit:** Mobile accuracy <95% after fine-tuning, or cloud policy approved.
- **Compliance check:** `ml/inference.py` behind `services/ocr.py`; all predictions reference `ocr_model_versions`.

<a id="adr-005-signed-qr--fail-closed-validation"></a>
## ADR-005: Signed QR + fail-closed validation

- **Status:** Accepted
- **Date:** 2026-12-16
- **Context:** A student must not be able to submit another student's marksheet for higher marks. Identity on a photo alone is forgeable.
- **Decision:** Embed a time-bound HMAC-signed QR (student, exam, template, nonce) and validate it before OCR; reject on any failed gate and audit the reason.
- **Alternatives:** Roll number typed by student (forgeable); filename-based identity (forgeable); manual teacher verification (rejected by user).
- **Consequences:**
  - Positive: cross-student fraud blocked server-side; replay and expiry handled; strong evidence trail.
  - Negative: QR must be visible; secret management and rotation needed.
- **Compliance check:** Fraud test suite covers signature, expiry, identity, nonce reuse, duplicate hash; see [TRD_SECURITY.md §10](./TRD_SECURITY.md#10-security-tests-required).

<a id="adr-006-in-process-tasks-now-queue-later"></a>
## ADR-006: In-process tasks now, queue later

- **Status:** Accepted
- **Date:** 2026-12-16
- **Context:** Upload processing target is ≤10 s; MVP is single-process. Adding Redis/Celery now increases setup and learning cost.
- **Decision:** Return `202` and process OCR/calculation with FastAPI `BackgroundTasks` using a fresh DB session; frontend polls status.
- **Alternatives:** Synchronous request (UI timeout risk); Celery/Redis from day one (ops overhead); client-side OCR (insecure).
- **Consequences:**
  - Positive: simple local demo; clear status UX; no queue infrastructure.
  - Negative: tasks lost on process restart; no horizontal scaling.
- **Trigger to revisit:** Processing >10 s, >50 concurrent uploads, or need for retries across restarts.
- **Compliance check:** Service interfaces do not expose BackgroundTasks; swapping to a worker does not change routers.

<a id="adr-007-pure-calculation-engine--config-in-database"></a>
## ADR-007: Pure calculation engine + config in database

- **Status:** Accepted
- **Date:** 2026-12-16
- **Context:** Formula values (90/10, 50/50, 60% target, 50/60/70 bands) came from the college workbook and may change. Results must be reproducible.
- **Decision:** Implement attainment math as framework-independent pure functions over typed inputs; store immutable versioned `attainment_configs` and record `config_version` on each run.
- **Alternatives:** Constants in code (requires redeploy); formulas only in Excel (not automatable); UI-side calculation (untrusted).
- **Consequences:**
  - Positive: parity unit tests, deterministic recalculation, auditable inputs.
  - Negative: extra configuration screens/migrations; missing inputs must be handled explicitly.
- **Compliance check:** Calculation module imports no FastAPI/SQLAlchemy; parity tests against workbook sample pass; `BLOCKED` on missing inputs.

<a id="adr-008-reference-workbook-as-export-template"></a>
## ADR-008: Reference workbook as export template

- **Status:** Accepted
- **Date:** 2026-12-16
- **Context:** Output must match `D:\1BCS302-OOPJ.xlsx` exactly in sheet names/columns. openpyxl can preserve layout but does not recalculate cached formula results.
- **Decision:** Copy the reference workbook into `backend/assets/`, load it with openpyxl, write computed values through an isolated `reports/cell_map.py`, and save a new file. Preserve known anomalies per documented defaults (fill `F14`, keep CES workbook-exact).
- **Alternatives:** Generate workbook from scratch (layout drift); use Excel automation (not cross-platform); return CSV (not acceptable format).
- **Consequences:**
  - Positive: exact structure, simple diff test, no server Excel dependency.
  - Negative: cell addresses are coupled to the workbook version; formula cells may need value writes.
- **Compliance check:** Workbook diff test passes; anomaly decisions documented in [PRD_FORMULAS.md](./PRD_FORMULAS.md).

<a id="adr-009-jwt-access--refresh-cookie"></a>
## ADR-009: JWT access + refresh cookie

- **Status:** Accepted
- **Date:** 2026-12-16
- **Context:** Mobile browser clients need stateless auth with short-lived credentials and a way to revoke sessions.
- **Decision:** Use short-lived HS256 access tokens in memory and a rotating refresh token in an httpOnly cookie, with `jti` revocation on logout.
- **Alternatives:** localStorage tokens (XSS risk); server sessions everywhere (sticky state); no refresh (poor UX).
- **Consequences:**
  - Positive: low XSS exposure, revocable sessions, simple API calls.
  - Negative: cookie/CSRF handling required for refresh endpoint; token rotation bookkeeping.
- **Compliance check:** Auth tests verify expiry, issuer/audience, role claims, rotation, and logout revocation.

<a id="adr-010-append-only-audit-log"></a>
## ADR-010: Append-only audit log

- **Status:** Accepted
- **Date:** 2026-12-16
- **Context:** Marks disputes require evidence of who uploaded what, when, and why a submission was rejected or an export generated.
- **Decision:** Store audit events as append-only rows with actor, role, action, entity, details, IP, user agent, and correlation ID; expose read-only via admin API.
- **Alternatives:** Application logs only (unstructured, short retention); mutable audit table (tamper risk).
- **Consequences:**
  - Positive: dispute resolution, compliance-friendly, debugging support.
  - Negative: storage grows; details must be redacted carefully.
- **Compliance check:** No audit update/delete endpoint; audit coverage test passes for critical actions.

<a id="adr-011-one-active-model-version"></a>
## ADR-011: One active model version

- **Status:** Accepted
- **Date:** 2026-12-16
- **Context:** OCR accuracy changes with retraining; old results must remain explainable.
- **Decision:** Keep a model registry with artifacts and metrics; exactly one version is active at a time; every prediction records the version used.
- **Alternatives:** Always use latest file path (breaks reproducibility); no registry (no metrics comparison).
- **Consequences:**
  - Positive: rollback by reactivation, per-result explainability, measured gates before activation.
  - Negative: artifact storage and checksum bookkeeping.
- **Compliance check:** DB constraint/test enforces one active row; predictions reference model version.

<a id="adr-012-single-repo-docs-folder"></a>
## ADR-012: Single repo, all docs in `docs/`

- **Status:** Accepted
- **Date:** 2026-12-16
- **Context:** User requested every markdown document to live in one place; PRD/TRD/architecture docs grow over time.
- **Decision:** Keep a single project folder with `backend/`, `frontend/`, and `docs/`; all `.md` files go in `docs/` with stable names and cross-links.
- **Alternatives:** Wiki (offline access lost); docs beside code (user requirement violated); multiple doc roots (confusing).
- **Consequences:**
  - Positive: one place to review documentation; links are relative and reviewable.
  - Negative: docs folder must be disciplined to avoid duplication.
- **Compliance check:** Glob of `**/*.md` shows only files under `docs/`.

---

<a id="14-decision-backlog"></a>
## 14. Decision Backlog (open items with triggers)

| Item | Current default | Trigger to decide | Owner |
|---|---|---|---|
| Replace in-process tasks with queue | BackgroundTasks | >10 s processing or >50 concurrent uploads | Developer |
| Move to PostgreSQL | SQLite WAL | Hosting/concurrency need | Developer/operator |
| Cloud OCR fallback | Local CNN only | Mobile accuracy <95% after fine-tuning | ML owner |
| CES weighted mode | Workbook-exact | College confirms corrected formula | College/admin |
| `CO Attainment!F14` blank | Fill formula | College wants blank preserved | College/teacher |
| SSO instead of email/password | JWT login | College SSO policy | Admin |
| Multi-college tenancy | Single college | Second college onboarding | Product owner |
| Model activation threshold | Accuracy gates in TRD | Gate fails repeatedly | ML owner |

To change an accepted decision, write a new ADR that says "Supersedes ADR-xxx" and keep the original unchanged.

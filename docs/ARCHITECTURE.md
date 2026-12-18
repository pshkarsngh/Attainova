# Architecture Document — Automated College Internal Marks & CO/PO Attainment System

| Field | Value |
|---|---|
| Version | 1.0 |
| Status | Ready for build |
| Last updated | 2026-12-16 |
| Document owner | College project team |
| Product spec | [PRD.md](./PRD.md) |
| Technical reqs | [TRD.md](./TRD.md) |
| Implementation detail | [TRD_ARCHITECTURE.md](./TRD_ARCHITECTURE.md) |
| Detailed views | [ARCHITECTURE_VIEWS.md](./ARCHITECTURE_VIEWS.md) |
| Decisions | [ARCHITECTURE_DECISIONS.md](./ARCHITECTURE_DECISIONS.md) |
| Research | [ARCHITECTURE_RESEARCH_NOTES.md](./ARCHITECTURE_RESEARCH_NOTES.md) |
| Checklist | [ARCHITECTURE_CHECKLIST.md](./ARCHITECTURE_CHECKLIST.md) |

---

## 1. Purpose and Scope

This is the **system-level architecture document**. It describes the structures, views, and decisions that are expensive to change: boundaries, containers, components, quality-attribute tactics, and deployment topology.

It is deliberately distinct from:

- [PRD.md](./PRD.md) — what the product does and why.
- [TRD.md](./TRD.md) — testable technical requirements (`TR-xx`).
- [TRD_ARCHITECTURE.md](./TRD_ARCHITECTURE.md) — implementation-level layout, config keys, storage paths, and error model.

**In scope:** stakeholders/concerns, architecturally significant requirements, C4 context + container views, 4+1 view index, decision summary, quality tactics, evolution risks.

**Out of scope:** individual function signatures, exact cell addresses, endpoint field lists, line-by-line code structure (see TRD appendices).

---

## 2. Stakeholders and Concerns

| Stakeholder | Main concern | View that answers it |
|---|---|---|
| Student | "Can I upload quickly and see my result? Is my mark safe?" | Context, scenarios, process |
| Teacher | "Can I set up exams and trust class reports?" | Container, logical, scenarios |
| Admin | "Are roles, formulas, and audit under control?" | Logical, decisions, physical |
| Developer | "Where does code go and what can depend on what?" | Development, component |
| Operator | "How do I run, back up, and restore it?" | Physical/deployment |
| College examiner | "Does the Excel match our workbook?" | Logical, scenarios, ADR-008 |

Architecture balances these concerns through **separate views** rather than one overloaded diagram (ISO/IEC 42010 principle).

---

## 3. Architecturally Significant Requirements (ASRs)

These are the requirements that shape the structure. Each is a quality-attribute scenario with a measurable response.

| ID | Attribute | Stimulus | Required response | Measure |
|---|---|---|---|---|
| QA-01 | Security / integrity | Student A uploads student B's marksheet | Reject before OCR, log reason | 0 wrong-student acceptances |
| QA-02 | Accuracy | Clear photo of controlled template | Extract all marks with confidence | ≥98% clean, ≥95% mobile |
| QA-03 | Fail-closed behavior | A digit is ambiguous or blurred | Reject whole sheet, never impute | 100% of low-confidence cases rejected |
| QA-04 | Performance | Student submits one photo | Status becomes terminal | ≤10 s median; reads ≤300 ms p95 |
| QA-05 | Modifiability | College changes 90/10 or 50/50 weights | New config version; no code change | Config-only change, recalc works |
| QA-06 | Isolation | Two teachers use the platform | Neither sees the other's data | 0 cross-teacher leaks in tests |
| QA-07 | Auditability | Any upload/rejection/export occurs | Immutable event with correlation ID | 100% of critical actions logged |
| QA-08 | Report fidelity | Teacher exports results | `.xlsx` matches reference structure | Sheet/column diff passes |
| QA-09 | Deployability | Fresh machine runs demo | Backend + frontend start | Documented steps succeed |
| QA-10 | Evolution | PostgreSQL or cloud OCR introduced | Containers swapped, API unchanged | No router/UI changes |

Source: PRD goals G1–G7, TRD NFRs, and anti-fraud requirements.

---

## 4. Architectural Principles

| ID | Principle | Meaning here |
|---|---|---|
| A-P1 | Everything is a trade-off | Local model over cloud = privacy/control vs setup effort; SQLite over PostgreSQL = simplicity vs concurrency |
| A-P2 | Why beats how | Every structural choice has an [ADR](./ARCHITECTURE_DECISIONS.md) with rationale |
| A-P3 | Separation of concerns | UI, API, domain, persistence, OCR, calculation, export are separate containers/components |
| A-P4 | Quality-driven design | ASRs, not just features, determine boundaries |
| A-P5 | Conceptual integrity | One naming scheme, one source of truth for formulas, one error model |
| A-P6 | Fail closed | Identity and confidence gates reject rather than guess |
| A-P7 | Thin edges, thick domain | Frontend and routers stay dumb; services own rules |
| A-P8 | Last responsible moment | Defer queue/Postgres/SSO until triggers in ADRs are hit |
| A-P9 | Decisions are recorded | Change a decision by writing a new ADR, not editing history |
| A-P10 | Fitness functions | Tests enforce parity, isolation, fraud, and export structure continuously |

---

## 5. C4 Level 1 — System Context

```mermaid
flowchart LR
    Student((Student<br/>mobile browser))
    Teacher((Teacher<br/>desktop browser))
    Admin((Admin<br/>desktop browser))
    App[Marks & CO/PO Attainment System<br/>web application]
    Workbook[(Reference workbook<br/>1BCS302-OOPJ.xlsx)]
    College[(College records<br/>SEE marks / CES counts)]

    Student -->|upload marksheet photo, view own result| App
    Teacher -->|setup exams, view reports, export| App
    Admin -->|manage users, CO/PO, audit| App
    App -->|read layout and formulas at build time| Workbook
    College -->|P1: imported marks / survey data| App
    App -->|xlsx and pdf reports| Teacher
```

External interfaces:

| Boundary | Direction | Contract |
|---|---|---|
| Browser ↔ App | HTTPS JSON | [TRD_API.md](./TRD_API.md) |
| Workbook → App | File copy at setup | `backend/assets/1BCS302-OOPJ.xlsx` |
| College data → App | File/API (P1) | SEE marks, CES counts |

---

## 6. C4 Level 2 — Containers

```mermaid
flowchart TB
    subgraph Client["Client device"]
        SPA["React SPA<br/>Vite + TypeScript + Tailwind<br/>role dashboards, camera upload"]
    end

    subgraph Server["Local server / future host"]
        API["FastAPI application<br/>REST + JWT + RBAC<br/>request orchestration"]
        OCR["OCR worker<br/>OpenCV + PyTorch CNN<br/>in-process task (MVP)"]
        CALC["Calculation engine<br/>pure Python + Decimal<br/>deterministic rules"]
        REPORT["Report engine<br/>openpyxl + ReportLab"]
        DB[("Database<br/>SQLite WAL → PostgreSQL")]
        FILES[("Local storage<br/>uploads, exports, model artifacts")]
        AUDIT[("Audit log<br/>append-only")]
    end

    SPA -->|HTTPS / JSON / JWT| API
    API -->|SQLAlchemy| DB
    API -->|background task| OCR
    OCR -->|read model + template| FILES
    OCR -->|per-digit confidence| API
    API -->|accepted marks| CALC
    CALC -->|results| DB
    API -->|report request| REPORT
    REPORT -->|read results| DB
    REPORT -->|write xlsx/pdf| FILES
    API -->|events| AUDIT
```

Container responsibilities:

| Container | Technology | Responsibility | Scaling trigger |
|---|---|---|---|
| React SPA | Vite/TS/Tailwind | Render state, capture photo, poll status | More UI teams |
| FastAPI app | Python/FastAPI | Auth, RBAC, validation, orchestration | Horizontal instances |
| OCR worker | OpenCV/PyTorch | QR decode, preprocessing, digit inference | >10 s or >50 concurrent uploads → queue |
| Calculation engine | Pure Python | All CO/PO math | CPU-bound batch recalcs |
| Report engine | openpyxl/ReportLab | Workbook/PDF generation | Large class exports |
| Database | SQLite → PostgreSQL | Durable academic + result data | Concurrency/hosting |
| Local storage | Filesystem | Images, exports, model artifacts | Multi-node → object storage |
| Audit log | DB table | Immutable evidence trail | Compliance retention |

---

## 7. C4 Level 3 — Component Summary

Backend component groups:

| Group | Components | Owns |
|---|---|---|
| Interface | routers, Pydantic schemas, dependencies | HTTP contract, auth guard, error mapping |
| Application services | auth, academics, exam, template, submission, export, audit | Use cases and transactions |
| Domain services | calculation, ocr orchestration | Rules independent of HTTP/DB |
| Infrastructure | repositories, DB session, file store, model registry | Persistence and artifacts |
| ML | preprocess, dataset, model, inference, train | Digit reading and training |

Frontend component groups:

| Group | Components | Owns |
|---|---|---|
| App shell | router, providers, API client | Session, role routing, token refresh |
| Student feature | exams, template, upload, status, results | Student flow |
| Teacher feature | setup, submissions, marks, attainment, exports | Teacher flow |
| Admin feature | users, academics, CO/PO, config, audit, models | Admin flow |
| Shared | layout, forms, error-message map, status badges | Reusable UI |

Full component diagram and interactions: [ARCHITECTURE_VIEWS.md](./ARCHITECTURE_VIEWS.md#2-c4-level-3-component-view).

---

## 8. 4+1 View Index

| View | Answers | Location |
|---|---|---|
| Logical | What are the domain objects and rules? | [Views §3](./ARCHITECTURE_VIEWS.md#3-logical-view), [Data Model](./TRD_DATA_MODEL.md) |
| Process | What runs at runtime and how do parts communicate? | [Views §4](./ARCHITECTURE_VIEWS.md#4-process-view) |
| Development | How is code organized and built? | [Views §5](./ARCHITECTURE_VIEWS.md#5-development-view), [TRD §4](./TRD_ARCHITECTURE.md#4-repository-layout) |
| Physical | Where does it run and how is it deployed? | [Views §6](./ARCHITECTURE_VIEWS.md#6-physical-deployment-view) |
| Scenarios | Does the architecture actually serve key use cases? | [Views §7](./ARCHITECTURE_VIEWS.md#7-scenarios-1-view) |

---

## 9. Quality Tactics

| ASR | Architectural tactic | Where enforced |
|---|---|---|
| QA-01 | Signed QR + identity check before OCR; DB partial unique constraint | [Security](./TRD_SECURITY.md#5-validation-order-fail-closed), [Data Model](./TRD_DATA_MODEL.md#6-submissions-and-ocr) |
| QA-02 | Controlled template + normalized coordinates + calibrated CNN | [OCR/ML](./TRD_OCR_ML.md) |
| QA-03 | Confidence/ambiguity gates; rejection is a first-class state | [OCR/ML §7](./TRD_OCR_ML.md#7-thresholds-and-rejection-rules) |
| QA-04 | Short transactions, in-process background task, indexed reads | [TRD §9](./TRD_ARCHITECTURE.md#9-background-processing) |
| QA-05 | Pure calculation engine + versioned `attainment_configs` | [ADR-007](./ARCHITECTURE_DECISIONS.md#adr-007-pure-calculation-engine--config-in-database) |
| QA-06 | Object-level scoping in repositories, not only role checks | [TRD_API §2](./TRD_API.md#2-rbac-matrix) |
| QA-07 | Central audit service + correlation ID middleware | [Security §8](./TRD_SECURITY.md#8-audit-design) |
| QA-08 | Reference workbook as template + isolated cell map | [ADR-008](./ARCHITECTURE_DECISIONS.md#adr-008-reference-workbook-as-export-template) |
| QA-09 | Local-first stack, documented run steps | [TRD §12](./TRD_ARCHITECTURE.md#12-deployment-local-first) |
| QA-10 | Service interfaces hide DB/storage/OCR implementations | [ADR-002](./ARCHITECTURE_DECISIONS.md#adr-002-sqlite-now-postgresql-later), [ADR-004](./ARCHITECTURE_DECISIONS.md#adr-004-local-cnn-first-cloud-ocr-later) |

---

## 10. Decision Summary

| ADR | Decision | Status |
|---|---|---|
| [ADR-001](./ARCHITECTURE_DECISIONS.md#adr-001-python-fastapi--react-vite) | Python/FastAPI + React/Vite | Accepted |
| [ADR-002](./ARCHITECTURE_DECISIONS.md#adr-002-sqlite-now-postgresql-later) | SQLite now, PostgreSQL later | Accepted |
| [ADR-003](./ARCHITECTURE_DECISIONS.md#adr-003-controlled-template-over-free-handwriting) | Controlled marksheet template | Accepted |
| [ADR-004](./ARCHITECTURE_DECISIONS.md#adr-004-local-cnn-first-cloud-ocr-later) | Local CNN first | Accepted |
| [ADR-005](./ARCHITECTURE_DECISIONS.md#adr-005-signed-qr--fail-closed-validation) | Signed QR + fail closed | Accepted |
| [ADR-006](./ARCHITECTURE_DECISIONS.md#adr-006-in-process-tasks-now-queue-later) | In-process tasks now | Accepted |
| [ADR-007](./ARCHITECTURE_DECISIONS.md#adr-007-pure-calculation-engine--config-in-database) | Pure engine + DB config | Accepted |
| [ADR-008](./ARCHITECTURE_DECISIONS.md#adr-008-reference-workbook-as-export-template) | Workbook as export template | Accepted |
| [ADR-009](./ARCHITECTURE_DECISIONS.md#adr-009-jwt-access--refresh-cookie) | JWT + refresh cookie | Accepted |
| [ADR-010](./ARCHITECTURE_DECISIONS.md#adr-010-append-only-audit-log) | Append-only audit | Accepted |
| [ADR-011](./ARCHITECTURE_DECISIONS.md#adr-011-one-active-model-version) | One active model version | Accepted |
| [ADR-012](./ARCHITECTURE_DECISIONS.md#adr-012-single-repo-docs-folder) | Monorepo, all docs in `docs/` | Accepted |

Open decisions and triggers: [ARCHITECTURE_DECISIONS.md §14](./ARCHITECTURE_DECISIONS.md#14-decision-backlog).

---

## 11. Constraints and Assumptions

**Constraints:** Python backend; web app; no manual mark entry in normal flow; exact workbook output; QR-visible controlled template; local demo first; student cannot edit marks.

**Assumptions:** students log in with college credentials; SEE and CES data become available digitally; QR is not physically damaged; one class/batch for MVP.

---

## 12. Architecture Risks and Evolution

| Risk | Effect | Evolution plan |
|---|---|---|
| In-process OCR blocks API under load | Upload latency grows | Move to Redis/Celery worker (ADR-006 trigger) |
| SQLite write contention | Locked uploads | PostgreSQL (ADR-002 trigger) |
| Local model accuracy insufficient | Rejection rate high | Own data fine-tuning, then cloud fallback (ADR-004) |
| Workbook layout changes | Export mismatch | Update `cell_map.py` + parity diff only |
| Multi-college tenancy | Data isolation model breaks | Per-tenant keys/config, new ADR |
| Formula interpretation disputed | Wrong attainment | Config version + new ADR, keep old results reproducible |

Architecture fitness checks live in [ARCHITECTURE_CHECKLIST.md](./ARCHITECTURE_CHECKLIST.md).

---

## 13. Definition of Architecture Done

1. All ASRs have a tactic and a verification path.
2. Context, container, component, deployment, and scenario views exist and agree on names.
3. Every high-impact choice has an ADR with rationale and consequences.
4. Open decisions have triggers.
5. Views and code structure are consistent (`TRD_ARCHITECTURE.md`).
6. [ARCHITECTURE_CHECKLIST.md](./ARCHITECTURE_CHECKLIST.md) passes review.

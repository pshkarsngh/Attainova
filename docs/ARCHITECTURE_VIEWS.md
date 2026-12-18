# Architecture — Detailed Views (4+1 + C4)

**Related:** [ARCHITECTURE.md](./ARCHITECTURE.md) · [Decisions](./ARCHITECTURE_DECISIONS.md) · [Data Model](./TRD_DATA_MODEL.md) · [API](./TRD_API.md)

This file holds the detailed views referenced by the main architecture document. View names are stable: Logical, Process, Development, Physical, Scenarios (+1), plus C4 Level 3 components.

---

## 1. View Index

| View | Stakeholder | Key question | Section |
|---|---|---|---|
| C4 L3 Component | Developer | Which code components exist and who calls whom? | [§2](#2-c4-level-3-component-view) |
| Logical | Teacher, Admin | What domain things and rules exist? | [§3](#3-logical-view) |
| Process | Student, Operator | What happens at runtime, including failures? | [§4](#4-process-view) |
| Development | Developer | How is code organized and validated? | [§5](#5-development-view) |
| Physical | Operator | Where does it run and how is it backed up? | [§6](#6-physical-deployment-view) |
| Scenarios | All | Does the architecture serve real use cases? | [§7](#7-scenarios-1-view) |

---

## 2. C4 Level 3 — Component View

### 2.1 Backend components

```mermaid
flowchart TB
    Client["React SPA"]
    Router["API Routers<br/>auth / admin / teacher / student / system"]
    Deps["Dependencies<br/>JWT, RBAC, DB session, scoping"]
    Services["Application Services<br/>auth, academics, exam, template,<br/>submission, export, audit"]
    Calc["Calculation Service<br/>pure functions + Decimal"]
    OcrSvc["OCR Service<br/>orchestration only"]
    Repos["Repositories<br/>scoped SQLAlchemy queries"]
    Db[("SQLite / PostgreSQL")]
    Preproc["Preprocess<br/>OpenCV"]
    Model["Digit CNN<br/>PyTorch"]
    Registry["Model Registry<br/>version + metrics"]
    Files[("Storage<br/>uploads / exports")]
    Report["Report Components<br/>cell_map, excel, pdf"]

    Client -->|HTTPS JSON JWT| Router
    Router -->|validate + authorize| Deps
    Router -->|use case call| Services
    Services -->|accepted marks| Calc
    Services -->|image + template| OcrSvc
    OcrSvc -->|decode QR / warp / crop| Preproc
    OcrSvc -->|predict boxes| Model
    Model -->|load weights| Registry
    Services -->|persist / query| Repos
    Repos -->|SQL| Db
    Services -->|store image / read template| Files
    Services -->|generate workbook| Report
    Report -->|read results| Db
    Report -->|write xlsx / pdf| Files
    Services -->|audit event| Db
```

### 2.2 Frontend components

```mermaid
flowchart TB
    Shell["App Shell<br/>router + providers"]
    Api["API Client<br/>typed fetch + refresh"]
    Auth["Auth Feature<br/>login + role guard"]
    Student["Student Feature<br/>exams, template, upload, status, result"]
    Teacher["Teacher Feature<br/>setup, submissions, marks, attainment, export"]
    Admin["Admin Feature<br/>users, academics, CO/PO, config, audit, models"]
    Shared["Shared UI<br/>layout, forms, error map, badges"]

    Shell --> Auth
    Shell --> Student
    Shell --> Teacher
    Shell --> Admin
    Student --> Shared
    Teacher --> Shared
    Admin --> Shared
    Auth --> Api
    Student --> Api
    Teacher --> Api
    Admin --> Api
    Api -->|JWT + Idempotency-Key| Backend["FastAPI application"]
```

### 2.3 C4 Level 4

Code-level structure is in [TRD_ARCHITECTURE.md §4](./TRD_ARCHITECTURE.md#4-repository-layout). No class diagram is maintained here; code is the source of truth.

---

## 3. Logical View

### 3.1 Domain clusters

| Cluster | Main entities | Rules |
|---|---|---|
| Identity | User, StudentProfile, TeacherProfile | Roles, ownership, login |
| Academics | Program, Subject, CourseOffering, Enrollment | Who teaches whom, what subject |
| Outcomes | CourseOutcome, ProgramOutcome, CoPoMap | CO→PO levels 0–3 |
| Assessment | Exam, ExamQuestion, Marksheet | Question→CO mapping, publish gate |
| Submission | Submission, QuestionMark, OcrPrediction | Status, confidence, uniqueness |
| Results | SeeMark, CesCount, CalculationRun, CoAttainment, PoAttainment | Workbook-exact attainment |
| System | AuditLog, OcrModelVersion, Export | Evidence, versioning, artifacts |

Full schema: [TRD_DATA_MODEL.md](./TRD_DATA_MODEL.md).

### 3.2 Submission state machine

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> REJECTED: QR / identity / duplicate / quality / confidence failure
    CREATED --> ACCEPTED: all checks pass
    ACCEPTED --> CALCULATED: engine succeeded
    ACCEPTED --> BLOCKED: SEE or CES missing
    BLOCKED --> CALCULATED: inputs supplied and recalculated
    REJECTED --> [*]: student re-uploads (new submission)
    CALCULATED --> [*]
```

### 3.3 Calculation run state machine

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> RUNNING
    RUNNING --> SUCCEEDED
    RUNNING --> BLOCKED: missing input
    RUNNING --> FAILED: unexpected error
    FAILED --> PENDING: admin retry
    SUCCEEDED --> [*]
    BLOCKED --> [*]
```

---

## 4. Process View

### 4.1 Upload, validation, OCR

```mermaid
sequenceDiagram
    participant S as Student SPA
    participant A as FastAPI
    participant V as Validation Services
    participant W as OCR Worker
    participant M as Model + Preprocess
    participant D as Database

    S->>A: POST /submissions/upload (image, exam_id, idempotency key)
    A->>D: create submission CREATED
    A-->>S: 202 submission_id
    A->>V: verify auth, exam, QR, identity, duplicates, quality
    alt any gate fails
        V->>D: status=REJECTED + reason_code + audit
        S->>A: poll status
        A-->>S: rejected + message
    else all gates pass
        V->>W: preprocess + infer boxes
        W->>M: QR decode, warp, crop, predict
        M-->>W: class + confidence per box
        alt confidence or range fails
            W->>D: status=REJECTED + reason_code + audit
        else accepted
            W->>D: question_marks + ocr_predictions + status=ACCEPTED
            W->>A: trigger calculation (async)
            A->>D: calculation run + attainment results
        end
        S->>A: poll status
        A-->>S: accepted/rejected + confidence
    end
```

Concurrency notes:

- Request transaction is short; OCR runs in a background task with its own session ([ADR-006](./ARCHITECTURE_DECISIONS.md#adr-006-in-process-tasks-now-queue-later)).
- Unique constraints, not application checks alone, prevent duplicate accepted rows.
- Student polling is read-only and indexed.

### 4.2 Calculation and export

```mermaid
sequenceDiagram
    participant T as Teacher SPA
    participant A as FastAPI
    participant C as Calculation Service
    participant D as Database
    participant R as Report Engine
    participant F as File Storage

    T->>A: POST /subjects/{id}/calculate
    A->>C: calculate_attainment(inputs, config)
    alt required SEE/CES data missing
        C-->>A: MissingInputError
        A->>D: run status=BLOCKED + reason
        A-->>T: 409 CALCULATION_BLOCKED_*
    else complete
        C-->>A: CalculationResult
        A->>D: persist results + run metadata
        A-->>T: 200 succeeded
    end
    T->>A: POST /subjects/{id}/export-excel
    A->>R: generate(course_offering, run)
    R->>D: read marks + attainment
    R->>F: write xlsx + register export
    A-->>T: export_id / download URL
```

---

## 5. Development View

### 5.1 Dependency rules

```text
api/ → services/ → repositories/ → models/
        ↓              ↓
     schemas/       db/session.py

ml/ and reports/ are imported by services only.
services never import api/routers.
calculation module imports no FastAPI, SQLAlchemy, or HTTP client.
```

### 5.2 Build and validation pipeline

```text
source change
  → ruff/format check
  → pytest (calculation parity, fraud, API, OCR fixtures)
  → alembic upgrade on temp DB
  → frontend npm run build
  → architecture checklist for changed views/ADRs
  → milestone demo
```

### 5.3 Module layout

See [TRD_ARCHITECTURE.md §4](./TRD_ARCHITECTURE.md#4-repository-layout). All documentation stays in `docs/` ([ADR-012](./ARCHITECTURE_DECISIONS.md#adr-012-single-repo-docs-folder)).

---

## 6. Physical / Deployment View

### 6.1 Local MVP

```mermaid
flowchart LR
    Phone[Student phone]
    PC[Teacher/Admin PC]
    Browser[Chrome / Edge]
    FE["Vite dev server<br/>localhost:5173"]
    BE["Uvicorn<br/>localhost:8000"]
    DB[("data/app.db<br/>SQLite WAL")]
    Store[("storage/<br/>uploads + exports")]
    Model[("models/<br/>digit-cnn-v1")]

    Phone --> Browser
    PC --> Browser
    Browser -->|HTTP| FE
    FE -->|JSON / JWT| BE
    BE --> DB
    BE --> Store
    BE --> Model
```

### 6.2 Production target (not MVP)

```mermaid
flowchart LR
    Users[Users]
    LB[Reverse proxy / TLS]
    Web[Web container<br/>built SPA]
    Api1[API container]
    Api2[API container]
    Worker[OCR/Report worker<br/>queue consumer]
    Queue[(Redis / broker)]
    PG[("PostgreSQL")]
    Obj[("Object storage")]
    Logs[Central logs + metrics]

    Users --> LB
    LB --> Web
    LB --> Api1
    LB --> Api2
    Api1 --> Queue
    Api2 --> Queue
    Queue --> Worker
    Api1 --> PG
    Api2 --> PG
    Worker --> PG
    Worker --> Obj
    Api1 --> Logs
    Worker --> Logs
```

Migration triggers are in [ADR-002](./ARCHITECTURE_DECISIONS.md#adr-002-sqlite-now-postgresql-later) and [ADR-006](./ARCHITECTURE_DECISIONS.md#adr-006-in-process-tasks-now-queue-later).

Backup unit for MVP: `data/app.db` + `storage/` + `backend/models/` copied together.

---

## 7. Scenarios (+1 View)

| Scenario (from PRD) | Flow through architecture | Views used |
|---|---|---|
| US-01 Student uploads own marksheet | SPA → API → validation → OCR → DB → status poll | Process §4.1, Context §5, Container §6 |
| US-02 Teacher sets up exam | SPA → teacher service → exam/template repos → DB | Component §2, Logical §3 |
| US-03 System reads marks automatically | OCR worker → preprocess → model → predictions → marks | Process §4.1, ADR-003/004 |
| US-04 Fraud prevention | Signed QR + identity gate + DB unique constraint + audit | ADR-005, Logical §3.2 |
| US-05 Auto calculation | Calculation service → config → result tables | Process §4.2, ADR-007, PRD_FORMULAS.md |
| US-06 Export | Report engine → workbook template → file storage → audit | Process §4.2, ADR-008 |

These scenarios validate that every major component is reachable from a real user goal and has a failure path.

---

## 8. Consistency Rules

1. Component names in diagrams match module names in `TRD_ARCHITECTURE.md`.
2. Entity names in the logical view match table names in `TRD_DATA_MODEL.md`.
3. Arrows labelled "SQL" mean repository layer only; routers never access DB directly.
4. Arrows labelled "task" mean asynchronous background processing; MVP uses in-process tasks.
5. "REJECTED" always carries a stable `rejection_code` from [TRD_API.md §8](./TRD_API.md#8-error-codes).
6. Changes to formulas update only `PRD_FORMULAS.md` and the calculation engine, never the UI.
7. Any change to a view requires running [ARCHITECTURE_CHECKLIST.md §3](./ARCHITECTURE_CHECKLIST.md#3-view-consistency).

# TRD — Data Model

**Related:** [TRD.md](./TRD.md) · [Architecture](./TRD_ARCHITECTURE.md) · [API](./TRD_API.md)

Database: SQLite (WAL) for MVP; schema must remain PostgreSQL-compatible. Naming: plural snake_case tables, `id` integer primary key, `created_at`/`updated_at` timestamps on mutable entities.

---

## 1. Conventions

| Rule | Detail |
|---|---|
| Primary key | `id` integer, autoincrement |
| Timestamps | UTC, ISO-8601; `created_at` required, `updated_at` where mutable |
| Money/marks | `Numeric(6,2)` / Python `Decimal` |
| Enums | Stored as strings with CHECK constraints |
| Soft delete | Only `users`, `subjects`, `course_offerings` (`is_active`) |
| Append-only | `submissions`, `question_marks`, `ocr_predictions`, `co_attainment`, `po_attainment`, `audit_logs` |
| Uniqueness | Enforced in DB, not only application |
| Indexes | Every FK + every frequent filter column |
| Migrations | Alembic only; no runtime `create_all` outside tests |

---

## 2. Entity Overview

```text
User ──< StudentProfile ──< Enrollment ──> CourseOffering ──> Subject
  │        └──< RefreshToken                  │
  └──< TeacherProfile ──< CourseOffering      ├──< Exam ──< ExamQuestion ──> CourseOutcome
                                              │        └──< Marksheet ──< Submission
Program ──< ProgramOutcome                    │                    ├──< QuestionMark
Subject ──< CourseOutcome ──< CoPoMap ──> ProgramOutcome          └──< OcrPrediction
                                              │
AttainmentConfig ──> CourseOffering           └──< CalculationRun ──> CoAttainment / PoAttainment
Submission ──> SeeMark / CesCount ──> IndirectAttainment
OcrModelVersion ──< OcrPrediction
Export, AuditLog ──> User (optional actor)
```

---

## 3. Identity and Access

### `users`

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| email | Text | UNIQUE, normalized lowercase |
| full_name | Text | required |
| password_hash | Text | Argon2id |
| role | Enum | `admin`, `teacher`, `student` |
| is_active | Boolean | default true |
| last_login_at | DateTime | nullable |
| created_at, updated_at | DateTime | |

Indexes: `role`, `is_active`.

### `student_profiles`

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| user_id | FK → users | UNIQUE |
| roll_no | Text | UNIQUE (college-wide) |
| program_id | FK → programs | nullable |
| batch | Text | e.g. `2024-28` |
| section | Text | nullable |

### `teacher_profiles`

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| user_id | FK → users | UNIQUE |
| employee_code | Text | UNIQUE, nullable |
| department | Text | nullable |

### `refresh_tokens`

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| user_id | FK → users | |
| jti | Text | UNIQUE from refresh JWT; used for rotation/revocation |
| token_hash | Text | SHA-256 of the refresh token; raw token is never stored |
| expires_at | DateTime | UTC |
| is_revoked | Boolean | default false |
| created_at | DateTime | append-only |

---

## 4. Academics

### `programs`

`id`, `code` (UNIQUE), `name`, `is_active`, timestamps.

### `subjects`

`id`, `code` (UNIQUE), `name`, `semester`, `academic_year`, `is_active`, timestamps.

### `course_offerings`

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| subject_id | FK → subjects | |
| teacher_id | FK → teacher_profiles | primary teacher |
| program_id | FK → programs | nullable |
| batch, section | Text | |
| academic_year, semester | Text | |
| is_active | Boolean | |
| UNIQUE | | (subject_id, academic_year, semester, section) |

### `student_enrollments`

`id`, `student_id` FK, `course_offering_id` FK, `enrolled_at`; UNIQUE(student_id, course_offering_id).

### `course_outcomes`

`id`, `course_offering_id` FK (or `subject_id` for reusable COs), `code` e.g. `1BCS302.1`, `description`, `is_active`; UNIQUE(course_offering_id, code).

### `program_outcomes`

`id`, `program_id` FK, `code` `PO1`…`PO12`/`PSO1`…, `type` enum `po`/`pso`, `description`; UNIQUE(program_id, code).

### `co_po_map`

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| course_offering_id | FK | scopes the matrix |
| co_id | FK → course_outcomes | |
| po_id | FK → program_outcomes | |
| level | Integer | CHECK 0–3 |
| UNIQUE | | (course_offering_id, co_id, po_id) |

### `attainment_configs`

| Column | Type | Default | Notes |
|---|---|---:|---|
| id | PK | | |
| course_offering_id | FK | | nullable = global default |
| version | Integer | 1 | increments per edit |
| formative_weight_pct | Numeric | 50 | `AT1` |
| summative_weight_pct | Numeric | 50 | `AT2` |
| direct_weight_pct | Numeric | 90 | `AT3` |
| indirect_weight_pct | Numeric | 10 | `AT4` |
| target_pct | Numeric | 60 | `T5` |
| level_1_min_pct | Numeric | 50 | `AX1` |
| level_2_min_pct | Numeric | 60 | `AX2` |
| level_3_min_pct | Numeric | 70 | `AX3` |
| ces_weighted_mode | Boolean | false | workbook-exact default |
| created_at | DateTime | | config rows are immutable; new version inserted |

---

## 5. Exams and Templates

### `exams`

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| course_offering_id | FK | |
| name | Text | `CIE-I`, `CIE-II`, `CIE-III`, `SEE`, `CES` |
| type | Enum | `cie1`, `cie2`, `cie3`, `see`, `ces` |
| max_marks | Numeric | |
| exam_date | Date | nullable |
| status | Enum | `draft`, `published`, `closed` |
| created_at, updated_at | DateTime | |

### `exam_questions`

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| exam_id | FK → exams | |
| question_no | Integer | e.g. 1 |
| sub_question_no | Integer | 0 = none |
| max_marks | Numeric | |
| co_id | FK → course_outcomes | required before publish |
| box_count | Integer | digit boxes for this question |
| sort_order | Integer | |
| UNIQUE | | (exam_id, question_no, sub_question_no) |

### `template_versions`

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| code | Text | UNIQUE, e.g. `marksheet-v1` |
| page_size | Text | `A4` |
| width_px, height_px | Integer | at 300 DPI |
| qr_region | JSON | normalized rect |
| fiducials | JSON | corner marker rects |
| digit_boxes | JSON | `[{question_id, x, y, w, h}]` normalized 0–1 |
| is_active | Boolean | |
| created_at | DateTime | |

### `marksheets`

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| student_id | FK → users/student_profiles | |
| exam_id | FK → exams | |
| template_version_id | FK → template_versions | |
| qr_payload | Text | signed token string |
| nonce | Text | UNIQUE |
| issued_at, expires_at | DateTime | |
| status | Enum | `issued`, `used`, `expired` |

Indexes: (student_id, exam_id), expires_at.

---

## 6. Submissions and OCR

### `submissions`

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| student_id | FK | from JWT, never from client |
| exam_id | FK | |
| marksheet_id | FK | nullable if QR invalid |
| image_path | Text | hashed storage path |
| image_hash | Text | SHA-256 |
| sha256_signature | Text | HMAC of QR, if decoded |
| mime_type, width, height | | validation evidence |
| status | Enum | `created`, `accepted`, `rejected` |
| rejection_code | Text | nullable; stable error code |
| confidence | Numeric | aggregate; nullable |
| model_version_id | FK | nullable |
| ip_address, user_agent | Text | audit evidence |
| idempotency_key | Text | UNIQUE, nullable |
| created_at, updated_at | DateTime | |
| UNIQUE partial | | one `accepted` per (student_id, exam_id) |

Indexes: (student_id, exam_id), status, image_hash, created_at.

### `question_marks`

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| submission_id | FK → submissions | |
| question_id | FK → exam_questions | |
| marks_obtained | Numeric | |
| confidence | Numeric | aggregated digit confidence |
| UNIQUE | | (submission_id, question_id) |

### `ocr_predictions`

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| submission_id | FK | |
| question_id | FK | |
| box_index | Integer | position within question |
| predicted_class | Text | `0`…`9`, `empty` |
| confidence | Numeric | softmax max |
| second_class | Text | nullable |
| second_confidence | Numeric | nullable |
| model_version_id | FK | |
| created_at | DateTime | |

---

## 7. Marks, Attainment, Results

### `see_marks`

`id`, `student_id`, `course_offering_id`, `marks` Numeric, `source` Text, `imported_at` DateTime; UNIQUE(student_id, course_offering_id).

### `ces_counts`

`id`, `course_offering_id`, `co_id`, `rating_level` Integer (0–4), `count` Integer, `updated_at`; UNIQUE(course_offering_id, co_id, rating_level).

### `ces_responses` (P1 digital form)

`id`, `course_offering_id`, `student_id`, `co_id`, `rating` Integer, `created_at`; UNIQUE(course_offering_id, student_id, co_id).

### `indirect_attainment`

`id`, `course_offering_id`, `co_id`, `percent` Numeric, `level` Integer, `config_version` Integer, `created_at`.

### `calculation_runs`

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| course_offering_id | FK | |
| exam_ids | JSON | inputs |
| status | Enum | `pending`, `running`, `succeeded`, `blocked`, `failed` |
| reason_code | Text | nullable |
| config_version | Integer | |
| model_version | Text | nullable |
| input_hash | Text | deterministic snapshot |
| correlation_id | Text | |
| created_at, finished_at | DateTime | |

### `co_student_marks`

`id`, `calculation_run_id` FK, `student_id`, `co_id`, `obtained` Numeric, `max_marks` Numeric, `percent` Numeric; UNIQUE(run, student, co).

### `co_attainment`

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| calculation_run_id | FK | |
| co_id | FK | |
| formative_level | Numeric | B in workbook |
| summative_level | Numeric | C |
| direct_level | Numeric | D |
| indirect_level | Numeric | E |
| final_level | Numeric | F |
| final_percent | Numeric | where applicable |
| created_at | DateTime | append-only |

### `po_attainment`

`id`, `calculation_run_id`, `po_id`, `mapping_avg` Numeric, `direct` Numeric, `indirect` Numeric, `final` Numeric, `created_at`.

---

## 8. System Tables

### `ocr_model_versions`

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| version | Text | UNIQUE, e.g. `digit-cnn-v1` |
| artifact_path | Text | `models/<version>/model.pt` |
| metrics | JSON | accuracy, per-digit, confusion summary |
| is_active | Boolean | only one active |
| created_at | DateTime | |

### `exports`

`id`, `course_offering_id`, `type` enum `xlsx`/`pdf`, `file_path`, `checksum`, `generated_by` FK, `calculation_run_id` FK, `created_at`.

### `audit_logs`

| Column | Type | Notes |
|---|---|---|
| id | PK | |
| actor_id | FK → users | nullable (system) |
| actor_role | Text | |
| action | Text | e.g. `SUBMISSION_REJECTED` |
| entity_type, entity_id | Text | |
| details | JSON | reason codes, confidence summary, no secrets |
| ip_address, user_agent | Text | |
| correlation_id | Text | |
| created_at | DateTime | immutable; no update/delete API |

Indexes: (actor_id, created_at), action, entity_type/entity_id, correlation_id.

---

## 9. Key Constraints and Invariants

1. Only one **accepted** submission per (student_id, exam_id).
2. `exam_questions.co_id` must be set before an exam can be `published`.
3. `marksheets.nonce` is unique and single-use.
4. `question_marks.marks_obtained` ≤ corresponding `exam_questions.max_marks`.
5. `co_po_map.level` in 0–3.
6. Only one active `ocr_model_versions` row.
7. `attainment_configs` rows are immutable; edits create a new version.
8. Audit rows cannot be modified through the API.
9. Teacher can query only offerings assigned to their `teacher_profiles`.
10. Student can query only their own submissions/marks.
11. Refresh tokens are stored only as hashes; rotation revokes the old `jti` and inserts a new row.

---

## 10. Migration Policy

- Initial migration creates the full schema above.
- Every schema change gets a named revision; downgrade must be safe for demo data.
- Seed script creates admin/teacher/student demo users and one subject with CO/PO mapping.
- Test suite runs `alembic upgrade head` against a temporary SQLite DB.
- PostgreSQL compatibility check: avoid SQLite-only column types in models; use `JSON` via SQLAlchemy generic type.

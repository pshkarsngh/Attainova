# Project Requirements — Automated College Internal Marks & CO/PO Attainment System

**Prepared:** 2026-12-16  
**Workspace:** `D:\Code\College Project`  
**Reference workbook:** `D:\1BCS302-OOPJ.xlsx`

---

## 1. Project Goal

Build a web application that automatically:

1. Reads handwritten marks from student marksheet photos.
2. Calculates internal marks without manual mark entry.
3. Saves results safely in a database.
4. Prevents one student from submitting another student's marksheet.
5. Calculates **CO / PO / PSO attainment** automatically for VTU-style reporting.
6. Generates college-format Excel/PDF reports.
7. Supports multiple teachers, multiple subjects, and multiple classes.

**Core promise:** student uploads a photo, and everything after that is automatic.

---

## 2. Problem Statement

Current process:

- Marks are written on handwritten sheets/books.
- Teachers or staff manually read and calculate marks.
- CO/PO attainment is calculated separately in Excel.
- Errors, delays, and mark manipulation are possible.
- Multiple teachers repeat the same manual work.

Required solution:

- A controlled, machine-readable marksheet template.
- Student login-bound photo upload.
- Automatic OCR/model reading.
- Automatic validation and calculation.
- Automatic CO/PO attainment using the college's exact formulas.
- Automatic report generation.

---

## 3. Scope

### In Scope

- Web app for students, teachers, and admins.
- Python backend.
- Student photo/camera upload.
- Structured marksheet template with QR/code + fixed digit boxes.
- Handwritten digit recognition model.
- Identity validation: uploaded sheet must belong to logged-in student.
- Auto total calculation.
- CO-wise marks calculation.
- CO attainment calculation.
- Indirect attainment from CES/survey data.
- PO/PSO attainment calculation.
- Excel/PDF export matching the reference workbook.
- Audit logs and duplicate rejection.
- Multi-teacher access with role-based permissions.

### Out of Scope for MVP

- Reading arbitrary handwriting anywhere on a page.
- Guessing marks when the photo or digits are unclear.
- Student-editable marks.
- Manual mark approval in the normal flow.
- Public/anonymous uploads.
- Full production hosting with high-scale infrastructure.

---

## 4. Users and Roles

### Student

- Log in.
- See assigned exams/subjects.
- View their marksheet template.
- Upload/click photo of their own filled marksheet.
- See submission status: processing, accepted, rejected, needs re-upload.
- View own marks and result after acceptance.

### Teacher

- Create/manage subjects, exams, and question structure.
- Map questions to COs.
- View class results.
- Import/enter SEE external marks source if required.
- View CO/PO attainment reports.
- Generate Excel/PDF exports.
- See rejected submissions and reasons.

### Admin

- Manage users and roles.
- Create programs, subjects, courses, batches, sections.
- Define COs, POs, PSOs.
- Configure CO–PO mapping matrix.
- Configure attainment weights and level bands.
- View audit logs.
- Manage OCR model versions.

---

## 5. End-to-End Workflow

1. Admin/teacher creates subject, exam, COs, POs/PSOs, and question structure.
2. Teacher maps each question/sub-question to a CO.
3. System generates a question-wise marksheet template:
   - QR/code containing student identity + exam identity + expiry/signature.
   - Fixed boxes for each digit.
   - Clear max-mark labels.
4. Student logs in and opens their exam.
5. Student photographs the filled marksheet using mobile/camera.
6. Backend validates:
   - logged-in student matches QR/roll number;
   - exam is active;
   - image quality is acceptable;
   - no accepted duplicate already exists.
7. OCR/model extracts question-wise marks with confidence scores.
8. Low-confidence or unreadable sheets are rejected automatically.
9. Accepted marks are saved.
10. System calculates:
    - total marks;
    - CO-wise student marks;
    - class formative CO attainment;
    - summative attainment;
    - indirect attainment;
    - final CO attainment;
    - direct and indirect PO/PSO attainment;
    - final PO/PSO attainment.
11. System generates Excel/PDF reports.
12. All events are written to an audit log.

---

## 6. Anti-Fraud Requirements

These are mandatory, not optional.

- No student can edit marks manually.
- Upload is bound to the logged-in student session.
- QR/roll number on the sheet must match the logged-in student.
- QR must be signed and time-bound so it cannot be reused indefinitely.
- Only one accepted record is allowed per student per exam.
- Duplicate image hash detection should reject repeated uploads.
- Mismatched QR/roll/name must be auto-rejected.
- Low-confidence OCR must be auto-rejected, never guessed.
- All uploads store image hash, timestamp, IP/device info, and OCR result.
- Teacher/admin manual corrections, if allowed later, must require a reason and be fully audited.
- Students can only access their own marks.
- Teachers can only access subjects/classes assigned to them.
- Admin actions must be logged.

---

## 7. Functional Requirements

| ID | Requirement |
|---|---|
| FR-01 | Role-based login for student, teacher, admin |
| FR-02 | Admin can create programs, subjects, courses, batches, sections |
| FR-03 | Teacher can create exams and internal tests CIE-I, CIE-II, CIE-III |
| FR-04 | Teacher can define question-wise max marks |
| FR-05 | Teacher can map each question/sub-question to a CO |
| FR-06 | Admin/teacher can define COs, POs, and PSOs |
| FR-07 | Admin/teacher can configure CO–PO mapping levels 0–3 |
| FR-08 | System generates student-specific signed QR marksheet template |
| FR-09 | Student can upload/capture marksheet photo |
| FR-10 | Backend validates student identity from QR/roll |
| FR-11 | Backend validates image quality and rejects bad photos |
| FR-12 | OCR/model extracts question-wise marks |
| FR-13 | System stores per-digit/per-question confidence |
| FR-14 | System rejects low-confidence/unreadable sheets |
| FR-15 | System auto-calculates total marks |
| FR-16 | System auto-calculates CO-wise marks |
| FR-17 | System auto-calculates formative CO attainment |
| FR-18 | System accepts/imports summative/SEE marks source |
| FR-19 | System calculates CES/indirect attainment |
| FR-20 | System calculates final CO attainment |
| FR-21 | System calculates direct and indirect PO/PSO attainment |
| FR-22 | System calculates final PO/PSO attainment |
| FR-23 | System generates Excel report in reference format |
| FR-24 | System generates PDF summary reports |
| FR-25 | System maintains audit logs |
| FR-26 | System prevents duplicate and cross-student submissions |
| FR-27 | Teachers can view class-level dashboards |
| FR-28 | Students can view own accepted result only |
| FR-29 | Admin can configure weights, target, and level bands |
| FR-30 | System supports multiple teachers and subjects independently |

---

## 8. Non-Functional Requirements

- Mobile-friendly upload/camera flow.
- Fast processing: target under 10 seconds per image for MVP.
- OCR confidence threshold must be configurable.
- No silent guessing: reject instead of guessing.
- All calculations must be server-side.
- Data isolation between teachers/classes.
- Audit trail for uploads, rejections, calculations, exports, and admin changes.
- Backups for database and uploaded images.
- Model versioning and prediction logging.
- Clear error messages for students and teachers.
- Local demo first; hosted deployment later.
- SQLite for MVP; PostgreSQL recommended for production.
- Secure password hashing and JWT/session expiry.
- Role checks enforced on every API endpoint.

---

## 9. Recommended Tech Stack

### Frontend

- React + Vite
- Tailwind CSS
- React Router
- Axios or Fetch
- Camera/upload component with image preview

### Backend

- Python 3.12+
- FastAPI
- SQLAlchemy
- Alembic
- Pydantic
- JWT authentication
- Role-based access control

### Database

- SQLite for local MVP
- PostgreSQL for production later

### OCR / ML

- OpenCV for preprocessing:
  - grayscale
  - deskew
  - noise removal
  - thresholding
  - box/cell detection
- CNN digit classifier:
  - classes: `0–9` + `empty`
  - PyTorch or TensorFlow
- MNIST/EMNIST pretraining
- Fine-tuning on own marksheet digit crops
- Confidence scoring and rejection

### Reports

- `openpyxl` or `xlsxwriter` for Excel
- ReportLab or WeasyPrint for PDF

### Storage

- Local filesystem for MVP uploads
- Object storage later, e.g. S3/MinIO

### Testing

- `pytest` for backend
- Frontend build checks
- Optional Playwright for end-to-end tests

### Deployment

- Local run first
- Docker later
- Hosted deployment after MVP validation

---

## 10. Proposed Data Model

### Identity and Access

- `users`
  - id, name, email, password_hash, role, is_active, created_at
- `roles`
  - admin, teacher, student
- `teacher_profiles`
- `student_profiles`
  - usn/roll_no, name, program, batch, section

### academics

- `programs`
- `program_outcomes`
  - code PO1–PO12, PSO1–PSO3, description
- `subjects`
  - code, name, semester, academic_year
- `course_offerings`
  - subject, teacher, batch/section, year
- `student_enrollments`
- `course_outcomes`
  - subject_id, code, description, e.g. `1BCS302.1`

### Exams and Questions

- `exams`
  - course_offering_id, name, type `CIE-I/CIE-II/CIE-III/SEE/CES`, max_marks, status, date
- `exam_questions`
  - exam_id, question_no, sub_question_no, max_marks, co_id, order

### Marks and Submissions

- `marksheets`
  - student_id, exam_id, template_version, qr_payload, issued_at, expires_at
- `submissions`
  - student_id, exam_id, image_path, image_hash, status, confidence, rejection_reason, created_at
- `question_marks`
  - submission_id, question_id, marks_obtained, confidence
- `see_marks`
  - student_id, subject_id/exam_id, marks, source, imported_at

### CO/PO Configuration

- `co_po_map`
  - co_id, po_id, level 0–3
- `attainment_configs`
  - formative_weight, summative_weight, direct_weight, indirect_weight, target_percent, level_1_min, level_2_min, level_3_min

### CES / Indirect

- `ces_responses`
  - student_id, co_id, rating
- `ces_counts`
  - co_id, rating_level, count
- `indirect_attainment`
  - co_id, percent, level

### Results

- `total_marks`
- `co_student_marks`
  - student_id, co_id, obtained, max, percent
- `co_attainment`
  - subject_id, co_id, formative_level, summative_level, direct_level, indirect_level, final_level, final_percent
- `po_attainment`
  - subject_id, po_id, direct, indirect, final_level, final_percent

### System

- `audit_logs`
  - user_id, action, entity, entity_id, details, ip, created_at
- `ocr_model_versions`
  - version, path, metrics, is_active
- `exports`
  - type, file_path, generated_by, created_at

---

## 11. Required API Groups

### Auth

- `POST /auth/login`
- `POST /auth/logout`
- `GET /auth/me`

### Admin Setup

- `POST /programs`
- `POST /subjects`
- `POST /course-offerings`
- `POST /users`
- `POST /course-outcomes`
- `POST /program-outcomes`
- `POST /co-po-map`
- `PUT /attainment-config`

### Teacher Setup

- `POST /exams`
- `POST /exam-questions`
- `POST /exams/{id}/generate-templates`
- `GET /subjects/{id}/students`

### Student Upload

- `GET /student/exams`
- `GET /student/marksheet/{exam_id}`
- `POST /submissions/upload`
- `GET /submissions/{id}/status`
- `GET /student/results`

### Teacher Reports

- `GET /teacher/subjects/{id}/submissions`
- `GET /teacher/subjects/{id}/marks`
- `GET /teacher/subjects/{id}/co-attainment`
- `GET /teacher/subjects/{id}/po-attainment`
- `POST /teacher/subjects/{id}/export-excel`
- `POST /teacher/subjects/{id}/export-pdf`

### System

- `GET /health`
- `GET /audit-logs`

---

## 12. Required Screens

### Common

- Login page
- Role-based dashboard
- Profile/logout

### Student

- My exams
- My marksheet template
- Upload photo
- Submission status
- Rejection reason
- My marks/result

### Teacher

- My subjects/classes
- Exam setup
- Question-to-CO mapping
- Template generation
- Submitted images/status list
- Class marks table
- CO attainment report
- PO/PSO attainment report
- Export buttons

### Admin

- User management
- Subject/program setup
- CO/PO/PSO setup
- CO–PO mapping matrix
- Attainment configuration
- OCR model versions
- Audit logs

---

## 13. Marksheet Template Requirements

The template is critical for reliable automation.

Must include:

- Student name and roll/USN.
- Subject name/code.
- Exam name/type.
- Academic year and semester.
- Signed QR/code with:
  - student id;
  - exam id;
  - template id;
  - issued timestamp;
  - expiry;
  - signature/hash.
- Fixed digit boxes for every question/sub-question.
- Clear question numbers matching `exam_questions`.
- Max marks printed beside each box.
- Separate sections for CIE-I/CIE-II/CIE-III if needed.
- High-contrast printable layout.
- Instruction: write one digit per box, fill blank boxes clearly/leave empty as defined.
- Template version printed for OCR compatibility.

---

## 14. OCR / Model Requirements

### Dataset

- MNIST/EMNIST for basic digit learning.
- Own cropped digit samples from the exact template.
- Empty/blank box class.
- Multiple handwriting styles.
- Multiple mobile camera conditions:
  - light/shadow;
  - slight rotation;
  - blur;
  - perspective tilt;
  - different phone resolutions.

### Preprocessing

- Detect QR and decode identity first.
- Detect/find fixed digit boxes using template coordinates.
- Perspective correction using QR/page corners.
- Grayscale conversion.
- Deskew.
- Contrast normalization.
- Noise removal.
- Cell cropping.
- Digit/empty classification.

### Model

- CNN classifier with 11 classes: `0,1,2,3,4,5,6,7,8,9,empty`.
- Confidence score per digit.
- Question-level confidence aggregation.
- Reject thresholds configurable.

### Training

- Baseline MNIST/EMNIST model.
- Fine-tune on own template crops.
- Data augmentation:
  - rotation;
  - translation;
  - scaling;
  - brightness;
  - blur;
  - perspective warp.
- Track accuracy per digit and per box position.
- Save model version metadata.

### Acceptance

- Target: high accuracy on clean template images.
- If confidence below threshold: reject, do not guess.
- If QR missing/invalid: reject immediately.
- If digit outside expected range for max marks: reject or flag based on configured rule.

---

## 15. Exact CO/PO Calculation Requirements

Source of truth: `D:\1BCS302-OOPJ.xlsx`.

Workbook sheets:

1. `CIE-I`
2. `CIE-II`
3. `CIE-III`
4. `IA`
5. `Course End Survey (CES)`
6. `CO Attainment`
7. `PO ATTAINMENT`
8. `Action Plan`

### 15.1 Global Configuration

From `IA`:

| Setting | Cell | Value |
|---|---|---:|
| Formative weight | `IA!AT1` | 50% |
| Summative weight | `IA!AT2` | 50% |
| Direct weight | `IA!AT3` | 90% |
| Indirect weight | `IA!AT4` | 10% |
| Target | `IA!T5` | 60% |
| Level 1 band | `IA!AX1` | 50% |
| Level 2 band | `IA!AX2` | 60% |
| Level 3 band | `IA!AX3` | 70% |
| Student count | `IA!AM4` | `='CIE-I'!R4` = 192 |

Level rule:

```text
percent < 50        -> Level 0
percent >= 70       -> Level 3
percent >= 60       -> Level 2
otherwise           -> Level 1
```

All final values should use the workbook's `ROUNDUP(value, 2)` behavior where applicable.

### 15.2 CIE Total Formulas

`CIE-I`:

```excel
P10 = SUM(MAX(SUM(D10:F10),SUM(G10:I10)),MAX(SUM(J10:L10),SUM(M10:O10)))
```

Meaning:

```text
best of Q1/Q2 + best of Q3/Q4
```

`CIE-II`:

```excel
P10 = SUM(MAX(SUM(D10:E10),SUM(G10:H10)),MAX(SUM(J10:K10),SUM(M10:O10)))
```

`CIE-III`:

```excel
L9 = SUM(MAX(SUM(D9:E9),SUM(F9:G9)),MAX(SUM(H9:I9),SUM(J9:K9)))
```

Attendance:

```excel
CIE-I:   R10 = Q10/$R$5*100
CIE-II:  R10 = Q10/$S$5*100
CIE-III: N9  = M9/$N$6*100
```

### 15.3 Per-Student CO Marks in `IA`

For CO1, example row 13:

```excel
AV13 = SUMIF($D$7:$AT$7,"1",$D13:$AT13)
AW13 = SUMIFS($D$9:$AT$9,$D$7:$AT$7,"1",$D13:$AT13,">"&-1)
AX13 = ROUNDUP(IF(AW13,AV13/AW13%,0),2)
```

Meaning:

```text
obtained = sum of marks whose CO mapping = 1
max      = sum of max marks for attempted questions of CO1
student CO % = ROUNDUP(obtained / max * 100, 2)
```

Same pattern repeats for CO2–CO6 in columns:

```text
CO1: AV / AW / AX
CO2: AY / AZ / BA
CO3: BB / BC / BD
CO4: BE / BF / BG
CO5: BH / BI / BJ
CO6: BK / BL / BM
```

### 15.4 Formative CO Attainment

For CO1:

```excel
AV11 = COUNTIF(AW13:AW204,">0")
AX11 = COUNTIF(AX13:AX204,">="&T5)
AX10 = IFERROR(AX11/AV11*100,0)
AX9  = IFERROR(IF(AX10<AX1,0,IF(AX10>=AX3,3,IF(AX10>=AX2,2,1))),0)
```

Meaning:

```text
eligible students = students with max marks > 0 for that CO
achieved students = students with student CO % >= 60
class CO % = achieved / eligible * 100
formative level = level(class CO %)
```

### 15.5 Summative Attainment

```excel
AU8  = IA!AT2                      ' 50
AU10 = T5/100*AU8                  ' 30
AU11 = IFERROR(COUNTIF(AU13:AU204,">="&AU10)/COUNT(AU13:AU204)*100,0)
AU12 = IF(AU11<AX1,0,IF(AU11>=AX3,3,IF(AU11>=AX2,2,1)))
```

Meaning:

```text
summative target marks = 60% of 50 = 30
summative % = students with SEE >= 30 / students with SEE marks * 100
summative level = level(summative %)
```

The same `IA!AU12` summative level is used for all COs in the `CO Attainment` sheet.

### 15.6 Indirect / CES Attainment

Counts come from `CIE-I` survey block:

```excel
B10 = 'CIE-I'!AD27
C10 = 'CIE-I'!AE27
...
```

Indirect percentage:

```excel
B8 = IFERROR((SUM(B10:B14)/$B$7)*100,0)
```

Indirect level:

```excel
B9 = IF(B8<IA!AX1,0,IF(B8>=IA!AX3,3,IF(B8>=IA!AX2,2,1)))
```

**Confirmation needed:** the workbook sums rating counts and divides by student count. It does not weight ratings by their 0–4 value. Implement exactly as workbook by default, with an optional corrected weighted mode if required.

### 15.7 CO Attainment Sheet

CO codes:

```excel
A9  = 'Course End Survey (CES)'!B4
...
A14 = 'Course End Survey (CES)'!G4
```

Formative level:

```excel
B9  = IF(IA!AV11,IA!AX9," ")
...
B14 = IF(IA!BK11,IA!BM9," ")
```

Summative level:

```excel
C9  = IF(IA!AV11,IA!AU12," ")
...
C14 = IF(IA!BK11,IA!AU12," ")
```

Direct total:

```excel
D9 = IFERROR(IA!$AT$2%*C9+IA!$AT$1%*B9,"")
```

```text
Total Attainment Direct = 50% * Summative + 50% * Formative
```

Indirect:

```excel
E9 = IF('Course End Survey (CES)'!B8,'Course End Survey (CES)'!B9,"")
```

Final CO:

```excel
F9 = IFERROR(ROUNDUP(IA!$AT$3%*D9+IA!$AT$4%*E9,2),"")
```

```text
Final CO Attainment = 90% * Direct + 10% * Indirect
```

Averages:

```excel
D15 = ROUNDUP(AVERAGE(D9:D14),2)
E15 = ROUNDUP(AVERAGE(E9:E14),2)
F15 = ROUNDUP(AVERAGE(F9:F14),2)
```

**Issue found:** `F14` is blank while `F9:F13` have the formula. Default implementation should copy the same formula into `F14`, unless the college wants the blank preserved.

### 15.8 PO/PSO Attainment Sheet

CO–PO mapping comes from `CIE-I`:

```excel
B9 = 'CIE-I'!AA19
C9 = 'CIE-I'!AB19
...
P9 = 'CIE-I'!AO19
```

Mapping levels are `0–3`.

Average mapping:

```excel
B15 = IFERROR(ROUNDUP(AVERAGE(B9:B14),2),"")
```

#### Direct PO

Rows `24:29`:

```excel
B24 = 'CO Attainment'!D9
D24 = IFERROR(ROUNDUP($B$24*B9/3,2),"")
```

```text
contribution = CO Direct Attainment Level * CO–PO mapping level / 3
```

Then:

```excel
D30 = SUM(D24:D29)
D31 = SUM(B9:B14)
D32 = IFERROR((D30/D31)*100,0)
D34 = IFERROR(ROUNDUP(D32*B15/100,2),"")
```

#### Indirect PO

Rows `39:44`:

```excel
B39 = 'CO Attainment'!E9
D39 = IFERROR(ROUNDUP($B$39*B9/3,2),"")
```

Then the same weighted-sum pattern produces `D49:R49`.

#### Final PO

```excel
B18 = D34
B19 = D49
B20 = IFERROR(ROUNDUP(IA!$AT$3%*B18+IA!$AT$4%*B19,2),"")
```

```text
Final PO Attainment = 90% * Direct PO + 10% * Indirect PO
```

Important: the PO sheet calculates direct and indirect PO separately, then combines them 90/10. It does not use the final CO value from `CO Attainment!F`.

---

## 16. Report / Export Requirements

The system must generate an Excel workbook matching the reference format, with these sheets:

1. `CIE-I`
2. `CIE-II`
3. `CIE-III`
4. `IA`
5. `Course End Survey (CES)`
6. `CO Attainment`
7. `PO ATTAINMENT`
8. `Action Plan`

Requirements:

- Preserve column layout and headings.
- Write computed values.
- Keep formulas where practical, or write values with a separate calculation sheet.
- Include student-wise marks.
- Include CO-wise attainment.
- Include PO/PSO attainment levels.
- Include averages.
- Generate PDF summaries for quick viewing.
- Export file name pattern: `{subject_code}_{exam}_{year}.xlsx`.
- Store every generated export in the `exports` table.

---

## 17. Milestones

| Phase | Work | Estimated Time |
|---|---|---:|
| M1 | FastAPI backend, DB, JWT, RBAC, project structure | 1–2 weeks |
| M2 | Subjects, students, exams, templates, CO/PO setup | 2 weeks |
| M3 | Digit OCR model training and evaluation | 2–4 weeks |
| M4 | Photo upload, validation, OCR extraction pipeline | 2–4 weeks |
| M5 | CO/PO calculation engine and Excel/PDF exports | 1–2 weeks |
| M6 | Security, testing, bug fixes, local deployment | 1–2 weeks |

### Total Estimate

- Presentation-level demo: **4–6 weeks**
- Proper working MVP: **2–3 months**
- Production-level system: **4–6 months+**
- If learning Python/ML from scratch: closer to **3–4 months**

---

## 18. Acceptance Criteria

The project is accepted when:

1. Student can log in and upload only their own marksheet.
2. QR/roll mismatch is rejected automatically.
3. Duplicate accepted submission is prevented.
4. Low-confidence/unreadable image is rejected, not guessed.
5. Marks are extracted question-wise.
6. Totals match the reference Excel formulas.
7. CO formative, summative, indirect, direct, and final values match the workbook logic.
8. PO/PSO direct, indirect, and final values match the workbook logic.
9. Reports export in the reference workbook format.
10. Multiple teachers can work independently without seeing each other's data unless permitted.
11. All important actions are audit logged.
12. No normal-case manual mark entry is required.

---

## 19. Open Decisions and Defaults

| Item | Default |
|---|---|
| Photo type | Individual student's own marksheet/page |
| Teacher role | Teacher manages exams/classes and views reports |
| OCR mode | Local trained model first; cloud optional later |
| Deployment | Local demo first |
| Auth | Email/password with JWT |
| Export format | Copy `D:\1BCS302-OOPJ.xlsx` structure |
| Scale | Single college/demo batch initially |
| Summative source | Import/attach SEE marks from result data/file |
| Indirect source | CES/survey counts, digital form later |
| Output | Both percentage and level where applicable |
| CES weighting | Use workbook formula exactly by default |
| `F14` blank | Copy formula into `F14` by default |

---

## 20. Immediate Next Build Tasks

1. Create FastAPI project structure.
2. Add SQLAlchemy models and Alembic migrations.
3. Implement JWT auth and RBAC.
4. Seed admin, teacher, and student users.
5. Create subject/exam/CO/PO setup APIs.
6. Build frontend skeleton with login and role dashboards.
7. Implement marksheet template generator.
8. Implement upload API with identity validation.
9. Add OCR preprocessing and baseline digit model.
10. Implement calculation engine using Section 15 formulas.
11. Implement Excel/PDF export.
12. Add audit logs and security hardening.
13. Test with sample data from `D:\1BCS302-OOPJ.xlsx`.

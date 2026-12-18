# Product Requirements Document — Automated College Internal Marks & CO/PO Attainment System

| Field | Value |
|---|---|
| Version | 1.0 |
| Status | Ready for build |
| Last updated | 2026-12-16 |
| Document owner | College project team |
| Source workbook | `D:\1BCS302-OOPJ.xlsx` |
| Supporting docs | [Research Notes](./PRD_RESEARCH_NOTES.md) · [Formula Spec](./PRD_FORMULAS.md) · [Checklist](./PRD_CHECKLIST.md) · [Full Requirements](./PROJECT_REQUIREMENTS.md) |

---

## 1. Product Purpose

A web app where a student uploads a photo of their filled marksheet and the system automatically reads the marks, validates the student's identity, calculates totals and CO/PO attainment, saves the result, and generates college-format reports — with no manual mark entry in the normal case.

**One-line pitch:** Photo in, verified marks and VTU CO/PO reports out.

---

## 2. Background and Problem

Teachers currently calculate internal marks and CO/PO attainment manually from handwritten sheets and Excel files. This causes:

- Slow, repetitive manual work.
- Calculation errors.
- Difficulty proving which student's sheet was used.
- Risk of a student submitting another student's sheet for higher marks.
- Repeated work across multiple teachers and subjects.

---

## 3. Goals

| ID | Goal | Measurable outcome |
|---|---|---|
| G1 | Remove manual mark entry | ≥95% of valid uploads accepted without human review |
| G2 | Prevent cross-student mark fraud | 0 accepted mismatched QR/roll submissions |
| G3 | Read handwritten marks reliably | ≥98% digit accuracy on clean template; ≥95% on normal mobile photos |
| G4 | Calculate exactly like the college workbook | 100% match with `D:\1BCS302-OOPJ.xlsx` formulas on sample data |
| G5 | Automate CO/PO reporting | Excel + PDF generated automatically after acceptance |
| G6 | Support multiple teachers | Teachers isolated by assigned subjects/classes |
| G7 | Provide auditability | 100% of uploads, rejections, calculations, and exports logged |

---

## 4. Non-Goals

These are explicitly **not** part of MVP:

- Reading free-form handwriting anywhere on a page.
- Guessing unclear marks.
- Student-editable marks.
- Anonymous/public uploads.
- Full cloud deployment.
- Manual review queue for normal cases.
- Production-scale multi-college tenancy.

---

## 5. Target Users

| Persona | Need | Main action |
|---|---|---|
| Student | Submit own marksheet quickly | Log in → upload photo → see result |
| Teacher | Set up exams and view class results | Create exam → map questions to COs → export reports |
| Admin | Manage people, rules, and system integrity | Create users/subjects → set CO–PO matrix → view audit logs |

---

## 6. Scope

### MVP / P0

- Email/password login with JWT.
- Roles: student, teacher, admin.
- Subject, exam, question, CO, PO/PSO setup.
- CO–PO mapping matrix.
- Signed, student-specific marksheet template QR.
- Mobile photo upload bound to logged-in student.
- Identity, duplicate, image-quality, and confidence validation.
- CNN digit reading from fixed boxes.
- Auto total and CO-wise marks.
- CO/PO/PSO calculation using the exact workbook formulas.
- Excel/PDF export in reference format.
- Audit logs.

### P1 — Soon After MVP

- SEE/external marks import from Excel.
- Digital CES feedback form.
- Teacher dashboard improvements.
- OCR model version management UI.
- Re-upload flow with reason codes.

### P2 — Later

- Cloud OCR fallback.
- Multi-college tenancy.
- SSO.
- Hosted deployment and backups.
- Model retraining pipeline UI.

---

## 7. User Stories and Acceptance Criteria

### US-01 — Student uploads own marksheet

**As a student, I want to upload a photo of my own marksheet so that my marks are calculated automatically.**

- Given I am logged in, when I open my exam, then I see only my own signed template.
- Given I upload a clear photo, when processing succeeds, then I see status `accepted`.
- Given the QR/roll does not match me, when I upload, then the system rejects it and logs the reason.
- Given I already have an accepted submission, when I upload again, then it is rejected as duplicate.

### US-02 — Teacher sets up exam

**As a teacher, I want to define questions and CO mapping so the system can calculate CO-wise marks.**

- Given I create an exam, when I add questions, then each question has max marks and a CO.
- Given a question has no CO, when I try to publish, then the system blocks publishing.
- Given the exam is published, when templates are generated, each student gets a unique signed QR.

### US-03 — System reads marks automatically

**As a teacher, I want marks read from photos so I do not enter them manually.**

- Given a valid image, when OCR runs, then every digit box has a value and confidence.
- Given any required box confidence is below threshold, when processing ends, then the submission is rejected, not guessed.
- Given accepted extraction, when marks are stored, then question-wise confidence is also stored.

### US-04 — Fraud prevention

**As an admin, I want cross-student submissions blocked so marks cannot be manipulated.**

- Given student A uploads student B's sheet, when validation runs, then the submission is rejected.
- Given a reused/expired QR, when validation runs, then the submission is rejected.
- Given a duplicate image hash, when validation runs, then the submission is rejected.

### US-05 — Auto calculation

**As a teacher, I want totals and CO/PO calculated automatically so I can trust and export results.**

- Given marks are accepted, when calculation runs, then totals match CIE formulas in the workbook.
- Given class marks exist, when CO/PO calculation runs, then results match the formula spec.
- Given calculation completes, when I open reports, then I see per-student and class-level values.

### US-06 — Export

**As a teacher, I want Excel/PDF reports so I can submit them to the college.**

- Given a subject/exam, when I click export, then an `.xlsx` file with the reference sheets is generated.
- Given export completes, when I open the file, then columns/headings match `D:\1BCS302-OOPJ.xlsx`.
- Given export is generated, when I view audit logs, then the export event is present.

---

## 8. Feature Prioritization

| ID | Feature | Priority | Goal served | Use case |
|---|---|---|---|---|
| F01 | Auth + RBAC | P0 | G6, G7 | Users log in with correct permissions |
| F02 | Academic setup | P0 | G6 | Admin/teacher create subject, class, exam |
| F03 | Question → CO mapping | P0 | G4, G5 | Teacher maps each box to a CO |
| F04 | CO–PO matrix | P0 | G4 | Admin sets mapping levels 0–3 |
| F05 | Signed QR template | P0 | G2, G3 | Student receives unique marksheet |
| F06 | Upload + validation | P0 | G1, G2 | Student uploads photo; system checks identity |
| F07 | OCR pipeline | P0 | G1, G3 | Digits read from fixed boxes |
| F08 | Reject rules | P0 | G2, G3 | Bad/mismatched images rejected |
| F09 | Marks calculation | P0 | G1, G4 | Totals and CO marks computed |
| F10 | CO/PO engine | P0 | G4, G5 | Attainment computed from workbook rules |
| F11 | Excel/PDF export | P0 | G5 | Reports generated automatically |
| F12 | Audit log | P0 | G7 | Every important event recorded |
| F13 | SEE import | P1 | G4 | External marks supplied digitally |
| F14 | Digital CES form | P1 | G4 | Indirect attainment automated |
| F15 | Cloud OCR fallback | P2 | G3 | Difficult images handled later |

---

## 9. UX Flow

```text
Admin/Teacher setup
  → Subject + exam + questions + CO mapping + CO–PO matrix
  → Generate student templates
Student login
  → Open my exam
  → Capture/upload marksheet photo
System
  → Decode QR → match student/exam → check duplicate
  → Preprocess image → OCR digit boxes → confidence check
  → Save marks → calculate totals → calculate CO/PO
  → Show accepted result
Teacher
  → View class marks → view CO/PO reports → export Excel/PDF
```

Key screens:

1. Login.
2. Role dashboard.
3. Subject/exam setup.
4. Question-to-CO mapping.
5. Template preview/generate.
6. Student upload.
7. Submission status and rejection reason.
8. Marks/results view.
9. CO/PO report.
10. Audit log.

---

## 10. Functional Requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-01 | Login/logout with JWT and role enforcement | P0 |
| FR-02 | Create programs, subjects, courses, batches, sections | P0 |
| FR-03 | Create CIE-I/CIE-II/CIE-III exams | P0 |
| FR-04 | Define question/sub-question max marks | P0 |
| FR-05 | Map each question to a CO | P0 |
| FR-06 | Define COs, POs, PSOs | P0 |
| FR-07 | Configure CO–PO mapping 0–3 | P0 |
| FR-08 | Generate signed QR templates | P0 |
| FR-09 | Upload photo/camera image | P0 |
| FR-10 | Validate QR/roll against logged-in student | P0 |
| FR-11 | Reject duplicate/expires QR/duplicate image hash | P0 |
| FR-12 | Preprocess image and detect digit boxes | P0 |
| FR-13 | Extract digits with confidence | P0 |
| FR-14 | Reject low-confidence extraction | P0 |
| FR-15 | Calculate CIE totals using workbook logic | P0 |
| FR-16 | Calculate CO-wise student marks | P0 |
| FR-17 | Calculate formative CO attainment | P0 |
| FR-18 | Calculate summative attainment from SEE marks | P0 |
| FR-19 | Calculate indirect attainment from CES | P0 |
| FR-20 | Calculate final CO attainment | P0 |
| FR-21 | Calculate direct/indirect PO/PSO attainment | P0 |
| FR-22 | Calculate final PO/PSO attainment | P0 |
| FR-23 | Export Excel in reference format | P0 |
| FR-24 | Export PDF summaries | P0 |
| FR-25 | Log all important actions | P0 |
| FR-26 | Import SEE marks from file | P1 |
| FR-27 | Digital CES form | P1 |

---

## 11. Non-Functional Requirements

| Category | Requirement |
|---|---|
| Usability | Student can upload in ≤3 taps after login |
| Performance | Processing target ≤10 seconds per image on local demo hardware |
| Accuracy | ≥98% clean template digit accuracy; ≥95% normal mobile photo accuracy |
| Reliability | Wrong-student acceptance = 0; duplicate acceptance = 0 |
| Security | Server-side RBAC on every endpoint; hashed passwords; signed time-bound QR |
| Privacy | Student sees only own marks; teacher sees assigned classes only |
| Auditability | All uploads, rejections, calculations, exports, admin edits logged |
| Maintainability | Calculation rules configurable, not hard-coded in UI |
| Compatibility | Mobile Chrome/Safari; desktop Chrome/Edge/Firefox |
| Scalability | SQLite MVP; PostgreSQL-ready schema |
| Recovery | Database and upload backups; exports stored persistently |

---

## 12. Success Metrics

| Metric | Target |
|---|---:|
| Auto-accept rate for valid uploads | ≥95% |
| Digit accuracy on clean template | ≥98% |
| Digit accuracy on normal mobile photos | ≥95% |
| Mismatched-student accepted submissions | 0 |
| Duplicate accepted submissions | 0 |
| Formula match with sample workbook | 100% |
| Report export success rate | ≥99% |
| Median processing time | ≤10 seconds |
| Teacher setup time per subject | ≤30 minutes |
| Student successful upload within 2 attempts | ≥90% |

---

## 13. Assumptions

- Students can log in with college-provided credentials.
- Marksheets use the controlled template with fixed digit boxes.
- The QR is visible and not damaged.
- SEE marks are available digitally or imported for summative calculation.
- CES counts are available for indirect calculation.
- Teachers will do one-time setup per subject/exam.
- Local demo uses SQLite and local file storage.

---

## 14. Constraints

- Backend must be Python.
- No manual mark entry in the normal path.
- No guessing when OCR is uncertain.
- Result files must match the reference workbook format.
- Student must not be able to edit marks.
- Multi-teacher data must be isolated.

---

## 15. Dependencies

- FastAPI + SQLAlchemy + Alembic.
- OpenCV for preprocessing.
- Trained CNN digit model.
- `openpyxl`/`xlsxwriter` for Excel generation.
- ReportLab/WeasyPrint for PDF.
- Reference workbook `D:\1BCS302-OOPJ.xlsx` for formulas and layout.

---

## 16. Risks and Mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Poor handwriting or blur | Wrong marks | Confidence threshold + auto-reject + re-upload |
| Student uses another sheet | Fraud | Signed QR + roll match + audit log |
| College formula differs | Wrong report | Configurable engine + formula spec + sample parity test |
| SEE data unavailable | Summative missing | Import flow; mark calculation blocked with clear reason |
| CES formula ambiguity | Wrong indirect value | Implement workbook default; allow corrected weighted mode |
| Model not accurate enough | Manual work returns | Controlled template + own training data + reject rules |
| Teacher setup burden | Low adoption | Reusable templates and mappings across exams |

---

## 17. Release Criteria

### Functionality

- All P0 features complete.
- Upload → validate → OCR → calculate → export works end to end.
- Formula parity verified against sample workbook.

### Usability

- Student can complete upload without instructions beyond UI prompts.
- Rejection reasons are human-readable.
- Teacher can map questions to COs without editing Excel.

### Reliability

- Zero accepted mismatched/duplicate submissions in test set.
- Low-confidence images rejected in 100% of test cases.
- Calculation deterministic for identical input.

### Performance

- Median processing ≤10 seconds.
- Export generation completes without timeout for a class of ~200 students.

### Supportability

- Logs include enough context to debug a rejected submission.
- Model version recorded for every prediction.
- Config changes are audited.

---

## 18. Milestones

| Milestone | Deliverable | Constraint-based estimate |
|---|---|---:|
| M1 | Backend scaffold, DB, auth, RBAC | 1–2 weeks |
| M2 | Academic setup, exam/question/CO/PO setup | ~2 weeks |
| M3 | Digit model training and evaluation | 2–4 weeks |
| M4 | Upload, validation, OCR pipeline | 2–4 weeks |
| M5 | Calculation engine + Excel/PDF export | 1–2 weeks |
| M6 | Security, testing, local deployment | 1–2 weeks |

**Proper MVP:** about 2–3 months.  
**Presentation demo:** about 4–6 weeks.

---

## 19. Open Questions and Defaults

| Question | Default decision |
|---|---|
| Individual booklet or class sheet? | Individual student's own sheet |
| Cloud or local OCR? | Local trained model first |
| Deployment? | Local demo first |
| Auth? | Email/password + JWT |
| Export format? | Exact reference workbook structure |
| Output values? | Both percentage and level |
| CES weighting? | Use workbook formula exactly by default |
| `F14` blank in workbook | Fill with same formula as `F9:F13` by default |

---

## 20. Definition of Done

A feature is done when:

1. Code is implemented and reviewed.
2. Tests cover the main path and rejection/error path.
3. Audit log entry exists where required.
4. RBAC is enforced.
5. It matches an acceptance criterion in this PRD.
6. Documentation is updated if behavior changed.
7. It passes the [PRD Checklist](./PRD_CHECKLIST.md).

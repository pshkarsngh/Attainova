# PRD Checklist — Best PRD and Release Readiness

Use this checklist before writing a PRD, before each milestone, and before release.

---

## 1. PRD Quality Checklist

### Purpose and Scope

- [ ] One-line pitch is clear.
- [ ] Problem is stated without mixing in the solution.
- [ ] Goals are measurable.
- [ ] Non-goals are explicit.
- [ ] MVP/P1/P2 scope is separated.

### Users and Features

- [ ] All personas are listed.
- [ ] Every P0 feature has a goal it serves.
- [ ] Every P0 feature has a use case.
- [ ] Critical flows are written as Given/When/Then.
- [ ] Features have IDs for traceability.

### Clarity

- [ ] Assumptions are listed.
- [ ] Constraints are listed.
- [ ] Dependencies are listed.
- [ ] Open questions have defaults.
- [ ] Risks have mitigations.
- [ ] No contradictory requirements.

### Testability

- [ ] Success metrics are numeric.
- [ ] Release criteria cover functionality, usability, reliability, performance, supportability.
- [ ] Definition of Done is agreed.
- [ ] Each requirement can be verified by a test or demo.

### Efficiency

- [ ] Main PRD is scannable (tables, short sections).
- [ ] Detailed specs are split into linked files.
- [ ] Timeline uses estimates/constraints, not false fixed dates.
- [ ] Document has version and last-updated date.

---

## 2. Feature Acceptance Checklist

For every implemented feature:

- [ ] Code exists.
- [ ] RBAC enforced.
- [ ] Happy path tested.
- [ ] Error/rejection path tested.
- [ ] Audit log written where required.
- [ ] UI message is understandable.
- [ ] Docs updated.
- [ ] Linked to a PRD requirement ID.

---

## 3. Student Flow Checklist

- [ ] Student can log in.
- [ ] Student sees only own exams.
- [ ] Student sees only own signed template.
- [ ] Student can upload/capture photo.
- [ ] Upload shows progress/status.
- [ ] Accepted result is visible.
- [ ] Rejection reason is visible.
- [ ] Duplicate upload is blocked.
- [ ] Student cannot edit marks.
- [ ] Student cannot see another student's data.

---

## 4. Teacher Flow Checklist

- [ ] Teacher can create exam.
- [ ] Teacher can add questions and max marks.
- [ ] Teacher can map every question to a CO.
- [ ] Teacher can generate templates.
- [ ] Teacher can view submissions and statuses.
- [ ] Teacher can view class marks.
- [ ] Teacher can view CO/PO reports.
- [ ] Teacher can export Excel and PDF.
- [ ] Teacher sees only assigned subjects/classes.

---

## 5. Admin Flow Checklist

- [ ] Admin can create users and assign roles.
- [ ] Admin can create subjects/programs/batches.
- [ ] Admin can define COs/POs/PSOs.
- [ ] Admin can configure CO–PO matrix.
- [ ] Admin can configure weights/target/level bands.
- [ ] Admin can view audit logs.
- [ ] Admin can manage model versions.

---

## 6. Anti-Fraud Checklist

- [ ] Upload bound to logged-in student.
- [ ] QR/roll/name mismatch rejected.
- [ ] Expired/reused QR rejected.
- [ ] One accepted record per student per exam.
- [ ] Duplicate image hash rejected.
- [ ] Low-confidence OCR rejected.
- [ ] Wrong exam rejected.
- [ ] Every rejection logged with reason.
- [ ] Manual override, if any, requires reason and is logged.
- [ ] No client-side-only security checks.

---

## 7. OCR Pipeline Checklist

- [ ] QR decoded before mark reading.
- [ ] Image quality checked.
- [ ] Perspective/skew handled.
- [ ] Digit boxes detected from template coordinates.
- [ ] Model outputs digit or empty class.
- [ ] Confidence stored per digit/question.
- [ ] Required-box confidence threshold enforced.
- [ ] Out-of-range marks rejected/flagged.
- [ ] Model version stored with prediction.

---

## 8. Calculation Parity Checklist

- [ ] CIE-I total formula matches workbook.
- [ ] CIE-II total formula matches workbook.
- [ ] CIE-III total formula matches workbook.
- [ ] Attendance formulas match workbook.
- [ ] Per-student CO obtained marks match `SUMIF` logic.
- [ ] Per-student CO max marks match `SUMIFS` logic.
- [ ] Student CO % uses `ROUNDUP(...,2)`.
- [ ] Class CO % uses achieved/eligible × 100.
- [ ] Level bands 50/60/70 applied.
- [ ] Summative target marks = 30 (60% of 50).
- [ ] Formative/summative weights = 50/50.
- [ ] Direct/indirect weights = 90/10.
- [ ] PO direct/indirect calculations use mapping/3.
- [ ] PO final = 90% direct + 10% indirect.
- [ ] Sample workbook comparison passes 100%.

See [PRD_FORMULAS.md](./PRD_FORMULAS.md) for exact formulas.

---

## 9. Export Checklist

- [ ] `.xlsx` file generated.
- [ ] Sheet names match reference workbook.
- [ ] Headings/columns match reference workbook.
- [ ] Student-wise marks included.
- [ ] CO attainment included.
- [ ] PO/PSO attainment included.
- [ ] Averages included.
- [ ] PDF summary generated.
- [ ] Export event logged.
- [ ] Export file persisted.

---

## 10. Security and Data Checklist

- [ ] Passwords hashed.
- [ ] JWT expiry configured.
- [ ] RBAC checked server-side on every endpoint.
- [ ] Uploaded files stored outside public static path.
- [ ] Image hashes stored.
- [ ] Database backups configured for demo.
- [ ] No sensitive data in logs.
- [ ] Input validation on all APIs.
- [ ] Error messages do not leak internal paths/secrets.

---

## 11. Release Readiness Checklist

### Functionality

- [ ] All P0 features complete.
- [ ] End-to-end demo passes.
- [ ] Formula parity passes.
- [ ] Export opens correctly.

### Usability

- [ ] Student and teacher flows reviewed.
- [ ] Rejection messages clear.
- [ ] Mobile upload tested.

### Reliability

- [ ] 0 mismatched acceptances in test set.
- [ ] 0 duplicate acceptances in test set.
- [ ] Low-confidence rejection tested.
- [ ] Calculation deterministic.

### Performance

- [ ] Median processing ≤10 seconds.
- [ ] ~200-student export completes.

### Supportability

- [ ] Logs sufficient for debugging.
- [ ] Model version recorded.
- [ ] Config changes audited.
- [ ] Known issues documented.

---

## 12. Milestone Gate Checklist

Before marking a milestone done:

- [ ] Demo prepared.
- [ ] PRD requirement IDs covered.
- [ ] Tests pass.
- [ ] Docs updated.
- [ ] Open questions reviewed.
- [ ] Risks rechecked.
- [ ] Next milestone dependencies confirmed.

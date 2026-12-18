# TRD Checklist — Technical Readiness and Definition of Done

Use before writing a TRD, before each milestone, and before release. Complements [PRD_CHECKLIST.md](./PRD_CHECKLIST.md).

---

## 1. TRD Quality Checklist

- [ ] PRD and TRD boundaries are clear (what/why vs how/test).
- [ ] Document has version, status, owner, last-updated date.
- [ ] Technical principles are stated.
- [ ] System context and external interfaces are listed.
- [ ] Technology choices include rationale and deferred alternatives.
- [ ] Component ownership matrix exists; no overlapping ownership.
- [ ] Every technical requirement has an ID.
- [ ] Every technical requirement has a priority.
- [ ] Every technical requirement has a verification method.
- [ ] NFRs are numeric where possible.
- [ ] Risks have technical mitigations.
- [ ] Open decisions have defaults and revisit triggers.
- [ ] Detailed specs are in linked appendices.
- [ ] Timeline maps to TR IDs.

---

## 2. Per-Feature Technical Done Checklist

For every implemented feature:

- [ ] Linked to PRD FR ID and TRD TR ID.
- [ ] Router → service → repository layering respected.
- [ ] Pydantic request/response schema defined.
- [ ] RBAC dependency applied.
- [ ] Object-level access check applied (student/teacher scoping).
- [ ] Domain error mapped to stable `error_code`.
- [ ] Happy path test added.
- [ ] Rejection/error path test added.
- [ ] Audit event written where required.
- [ ] Migration added if schema changed.
- [ ] Config value externalized if it may change.
- [ ] Docs updated.

---

## 3. Backend Checklist

- [ ] FastAPI app starts with `uvicorn app.main:app`.
- [ ] `/health` checks DB and model.
- [ ] Alembic upgrades from empty DB succeed.
- [ ] SQLAlchemy 2.x typed models used.
- [ ] WAL enabled for SQLite.
- [ ] All queries scoped by teacher/student where relevant.
- [ ] Unique constraints prevent duplicate accepted submissions.
- [ ] Soft delete used only where allowed; marks/audit append-only.
- [ ] Correlation ID middleware active.
- [ ] No raw SQL concatenation.
- [ ] No secrets in source/logs/responses.

---

## 4. Auth and RBAC Checklist

- [ ] Argon2id password hashing.
- [ ] JWT expiry, issuer, audience, `jti` enforced.
- [ ] Refresh token flow works and can be revoked.
- [ ] Role claims checked on every router.
- [ ] Student cannot access another student's records.
- [ ] Teacher cannot access unassigned subjects.
- [ ] Admin-only endpoints are admin-only.
- [ ] Failed login is rate-limited/audited.
- [ ] Token error responses are uniform.

---

## 5. Marksheet and QR Checklist

- [ ] Template version stored with coordinate map.
- [ ] QR payload includes student, exam, template, issued/expiry, nonce.
- [ ] QR signed with HMAC-SHA256 server secret.
- [ ] Signature verified before any OCR work.
- [ ] Expired QR rejected.
- [ ] Reused nonce/template rejected.
- [ ] QR student/exam must match route and session.
- [ ] QR secret is env-only and rotatable.

---

## 6. Upload and OCR Checklist

- [ ] MIME, size, and dimension limits enforced.
- [ ] Image metadata stripped; image re-encoded before storage.
- [ ] SHA-256 computed and duplicate checked.
- [ ] Stored outside static root; served only via authorized endpoint.
- [ ] Quality check rejects blur/low light/cropped sheet.
- [ ] Fiducials used for perspective normalization.
- [ ] Box coordinates from template version, not hardcoded pixels.
- [ ] Model version recorded per prediction.
- [ ] Confidence stored per digit and per question.
- [ ] Low-confidence boxes rejected, not guessed.
- [ ] Marks above question max rejected/flagged.
- [ ] Idempotency key prevents duplicate inserts on retry.
- [ ] Rejection reason code stored and shown to student.

---

## 7. Calculation Engine Checklist

- [ ] Engine is pure functions; no HTTP/DB dependencies inside.
- [ ] `Decimal` used for percentages.
- [ ] Excel `ROUNDUP(x,2)` behavior verified for positive values.
- [ ] CIE-I/II/III total rules selected by exam type.
- [ ] Per-student CO obtained/max/percent matches workbook logic.
- [ ] Formative class % and level match workbook logic.
- [ ] Summative target = 30 and level matches workbook logic.
- [ ] Indirect CES default matches workbook; weighted mode configurable.
- [ ] Direct = 50% formative + 50% summative.
- [ ] Final CO = 90% direct + 10% indirect.
- [ ] PO mapping contribution = CO level × mapping / 3.
- [ ] PO final = 90% direct + 10% indirect.
- [ ] Missing inputs produce `BLOCKED`, never silent zero.
- [ ] `config_version` and input snapshot stored.
- [ ] Recalculation is deterministic and idempotent.
- [ ] Parity test passes against sample workbook rows.

---

## 8. Export Checklist

- [ ] Reference workbook copied into `backend/assets/`.
- [ ] Sheet names and order match reference.
- [ ] Cell map lives in one module (`reports/cell_map.py`).
- [ ] Computed values written; template formulas preserved where required.
- [ ] Student-wise marks included.
- [ ] CO and PO attainment included.
- [ ] Averages included.
- [ ] Known anomalies handled per TRD default (F14 filled, CES workbook-exact).
- [ ] PDF summary generated.
- [ ] Export file persisted and registered in `exports`.
- [ ] Export event audit logged.
- [ ] Workbook opens without repair warnings.

---

## 9. Testing Checklist

- [ ] Unit tests for calculation functions (parity fixtures).
- [ ] Model inference tests on synthetic and real crops.
- [ ] API tests with FastAPI TestClient.
- [ ] Cross-student upload rejection test.
- [ ] Duplicate hash + duplicate accepted record tests.
- [ ] Expired/forged QR tests.
- [ ] Two-teacher isolation test.
- [ ] Error-path tests for every P0 endpoint.
- [ ] Migration test on clean DB.
- [ ] Export diff test against reference structure.
- [ ] Performance smoke test (~200 students export).
- [ ] CI runs tests + frontend build.

---

## 10. Security Checklist

- [ ] Threat model reviewed (forgery, replay, impersonation, IDOR, upload abuse).
- [ ] All validation server-side.
- [ ] Uploads not publicly served.
- [ ] Rate limits on login and upload.
- [ ] Audit log immutable via API.
- [ ] Secrets from environment only.
- [ ] Error messages do not leak paths/secrets/stack traces.
- [ ] Dependencies pinned; known vulnerabilities checked.

---

## 11. Operations Checklist

- [ ] `.env.example` documented.
- [ ] Local run instructions tested from clean clone.
- [ ] Backup command for DB + uploads documented.
- [ ] Restore drill completed.
- [ ] Structured logs include correlation ID.
- [ ] Model artifacts versioned with metrics.
- [ ] Health endpoint returns actionable status.

---

## 12. Milestone Gate Checklist

Before marking a milestone done:

- [ ] All TR IDs for the milestone pass their verification.
- [ ] PRD acceptance criteria covered by demo or test.
- [ ] Tests pass in clean environment.
- [ ] Alembic upgrade/downgrade verified.
- [ ] Docs updated.
- [ ] Open decisions reviewed.
- [ ] Risks rechecked.
- [ ] Next milestone inputs available (e.g., SEE/CES sample data).

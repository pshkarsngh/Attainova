# TRD — Security and Anti-Fraud Design

**Related:** [TRD.md](./TRD.md) · [API](./TRD_API.md) · [Data Model](./TRD_DATA_MODEL.md)

Security is a design constraint: every endpoint, query, and worker step must assume the caller is hostile.

---

## 1. Security Goals

| Goal | Mechanism |
|---|---|
| Only real users log in | Argon2id hashes, email uniqueness, rate-limited login |
| Students only submit their own sheet | JWT identity + signed QR + roll/exam match |
| Sheets cannot be forged/replayed | HMAC signature, expiry, unique nonce, single-use |
| Marks cannot be edited by students | No student write endpoint for marks; append-only tables |
| Teachers cannot see others' classes | Object-level scoping in repositories |
| Evidence survives disputes | Immutable audit log with IP, hash, correlation ID |
| Bad inputs cannot break the app | Strict validation, file limits, safe error mapping |

---

## 2. Authentication

### Registration/seed

- Admin creates users; self-registration is disabled for MVP.
- Demo seed creates one admin, teacher, and student.

### Password rules

- Minimum 12 characters; no shared/default passwords in production.
- Argon2id (memory 64 MB, iterations 3, parallelism 2); bcrypt fallback if Argon2 unavailable.
- Password hashes never leave the DB layer; never logged.

### Tokens

Access token claims:

```json
{
  "sub": "3",
  "role": "student",
  "iat": 1765884000,
  "exp": 1765884900,
  "iss": "marks-attainment-api",
  "aud": "marks-attainment-web",
  "jti": "b1e8…"
}
```

- Algorithm: HS256; secret from `JWT_SECRET`.
- Access TTL 15 min; refresh TTL 7 days; refresh tokens stored hashed with `jti` and revocable.
- Validate signature, expiry, issuer, audience, and role on every request.
- Logout revokes refresh `jti`; access token expires naturally.
- Failed login attempts are rate-limited and audited without locking accounts permanently (avoid denial of service).

---

## 3. Authorization

Two layers are mandatory:

1. **Role check** in router dependency: `require_roles("teacher", "admin")`.
2. **Object scoping** in service/repository:
   - Student: `student_id == current_user.id`.
   - Teacher: `course_offering.teacher_id == current_user.teacher_profile.id`.
   - Admin: full access, but actions audited.

IDOR rule: never trust an `id` in the path as authorization. Always join to the ownership relation before returning or mutating data.

---

## 4. Signed QR Marksheet

### Payload

```json
{
  "v": 1,
  "sid": 12,
  "eid": 7,
  "tid": 3,
  "n": "9f2c1a",
  "iat": 1765884000,
  "exp": 1765970400
}
```

`sid` student id, `eid` exam id, `tid` template version id, `n` nonce, timestamps.

### Token format

```text
v1.<base64url(payload)>.<base64url(HMAC_SHA256(QR_SIGNING_SECRET, "v1." + payload_b64))>
```

Properties:

- Signature verified before decoding any marks.
- `exp` checked against server time; clock skew tolerance ≤60 s.
- `n` is UNIQUE in `marksheets`; reused nonce is rejected.
- Secret from env, rotatable by keeping a list of active/previous secrets.
- QR never contains marks, max marks, or answers—only identity and validity metadata.

---

## 5. Validation Order (Fail Closed)

| Step | Check | Failure code |
|---|---|---|
| 1 | Authenticated student role | `FORBIDDEN_ROLE` |
| 2 | Exam exists, published, student enrolled | `EXAM_NOT_PUBLISHED` / `FORBIDDEN_OBJECT` |
| 3 | File MIME/size/dimensions | `UNSUPPORTED_MEDIA_TYPE` / `FILE_TOO_LARGE` |
| 4 | QR detected | `QR_MISSING` |
| 5 | HMAC signature valid | `QR_INVALID_SIGNATURE` |
| 6 | Not expired | `QR_EXPIRED` |
| 7 | `sid`/`eid` match session + route | `QR_IDENTITY_MISMATCH` |
| 8 | Nonce unused, template unused by another student | `QR_REUSED` |
| 9 | No accepted record for (student, exam) | `DUPLICATE_ACCEPTED` |
| 10 | SHA-256 not seen before | `DUPLICATE_IMAGE_HASH` |
| 11 | Image quality acceptable | `IMAGE_QUALITY_FAILED` |
| 12 | Boxes/fiducials located | `BOX_DETECTION_FAILED` |
| 13 | Digit confidence + ambiguity | `LOW_CONFIDENCE_DIGIT` / `AMBIGUOUS_DIGIT` |
| 14 | Marks ≤ max marks | `MARK_OUT_OF_RANGE` |
| 15 | Persist in one transaction | `INTERNAL_ERROR` |

No step may be skipped to "improve" acceptance rate.

---

## 6. Threat Model

| Threat | Attack | Mitigation |
|---|---|---|
| Cross-student fraud | Student A uploads B's sheet | JWT identity + QR `sid` match + enrollment check |
| QR forgery | Student edits QR payload | HMAC signature with server secret |
| Replay | Reuse old photo/QR | Expiry + nonce single-use + duplicate hash |
| Double submission | Submit twice for higher marks | Partial unique index on accepted submissions |
| IDOR | Change student/submission id in URL | Object scoping in every repository query |
| Privilege escalation | Student calls teacher/admin API | Role dependency + server-side role from token |
| Mass assignment | Client sends `marks_obtained` | Schemas omit mark write fields; server computes marks |
| Malicious upload | Executable/oversized/polyglot file | MIME + magic bytes + size + re-encode + static-off storage |
| Token theft | Stolen access token | Short TTL, refresh rotation, logout revocation |
| Brute force | Password guessing | Rate limit + audit |
| Config tampering | Change weights to inflate attainment | Admin-only config versions + audit + immutable rows |
| Model tampering | Load weaker model | Model registry with artifact hash + active flag + audit |
| Log injection | Newlines/forged log fields | Structured JSON logging with escaped fields |
| Data leak via errors | Paths/secrets in response | Generic 500; details only in logs |

---

## 7. File Handling

- Accept `image/jpeg`, `image/png`, `image/webp`; verify magic bytes, not just extension.
- Re-encode with Pillow/OpenCV to strip EXIF and embedded payloads.
- Store with SHA-256 filename under `storage/uploads/yyyy/mm/`; never in static root.
- Serve originals only through authorized endpoints with `Content-Disposition: attachment`.
- Compute `image_hash` before OCR; reuse for duplicate detection.
- Rate-limit upload attempts per student (e.g., 10/hour).

---

## 8. Audit Design

Every important event writes one append-only row:

- `USER_LOGIN`, `USER_LOGIN_FAILED`, `TOKEN_REFRESH`, `LOGOUT`
- `EXAM_PUBLISHED`, `TEMPLATES_GENERATED`
- `SUBMISSION_CREATED`, `SUBMISSION_REJECTED`, `SUBMISSION_ACCEPTED`
- `MARKS_CALCULATED`, `CALCULATION_BLOCKED`
- `EXPORT_GENERATED`, `CONFIG_CHANGED`, `MODEL_ACTIVATED`

Fields: actor id/role, action, entity type/id, details JSON, IP, user agent, correlation ID, timestamp.

Rules: no update/delete API; no secrets/tokens/full digit arrays in details; failures are audited too.

---

## 9. Secrets and Configuration

| Secret | Source | Rotation |
|---|---|---|
| `JWT_SECRET` | env | Rotate tokens; old access tokens expire |
| `QR_SIGNING_SECRET` | env | Keep previous secret in array during overlap |
| DB credentials | env / local SQLite file | Change in deployment config |
| Model artifacts | local files, checksum in registry | Activate new version |

Never commit `.env`; ship `.env.example` with placeholder values only.

---

## 10. Security Tests Required

1. Upload another student's QR → rejected with `QR_IDENTITY_MISMATCH`.
2. Modify QR payload → `QR_INVALID_SIGNATURE`.
3. Reuse expired QR → `QR_EXPIRED`.
4. Reuse same nonce → `QR_REUSED`.
5. Submit same image twice → `DUPLICATE_IMAGE_HASH` / `DUPLICATE_ACCEPTED`.
6. Student GET another student's submission → `FORBIDDEN_OBJECT`.
7. Teacher GET unassigned offering → `FORBIDDEN_OBJECT`.
8. Student POST teacher endpoint → `FORBIDDEN_ROLE`.
9. Upload `.exe` renamed `.jpg` → `UNSUPPORTED_MEDIA_TYPE`.
10. Send `marks_obtained` in request → ignored by schema; server value used.
11. Forge JWT with `role=admin` → `UNAUTHENTICATED`.
12. Verify audit rows exist for all above.

---

## 11. Privacy Notes

- Student sees only own marks and own submissions.
- Teacher sees only assigned offerings.
- Audit logs are admin-only and redacted.
- Uploaded images contain personal data; store within controlled directory and include in backups.
- No marks or personal data in client-side analytics (none in MVP).

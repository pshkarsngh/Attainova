# Architecture Checklist — Documentation Quality and Design Fitness

Use before writing/reviewing architecture docs, at each milestone, and before release. Complements [PRD_CHECKLIST.md](./PRD_CHECKLIST.md) and [TRD_CHECKLIST.md](./TRD_CHECKLIST.md).

---

## 1. Architecture Document Quality

- [ ] Version, status, owner, last-updated date present.
- [ ] Scope states what the doc covers and what it delegates elsewhere.
- [ ] Stakeholders and their concerns are listed.
- [ ] Architecturally significant requirements are measurable.
- [ ] Principles are stated with meaning, not slogans.
- [ ] Every ASR has a tactic and a verification path.
- [ ] Context and container diagrams exist.
- [ ] 4+1 view index exists and links to real sections.
- [ ] Decision summary links to ADRs.
- [ ] Constraints, assumptions, risks, and evolution triggers are listed.
- [ ] Definition of done is explicit.

---

## 2. Diagram Review (C4 Checklist)

For every Mermaid diagram:

- [ ] Has a clear title/heading.
- [ ] Diagram type and scope are obvious.
- [ ] Legend or naming convention is understandable.
- [ ] Every element has a name.
- [ ] Every element type is clear (person, container, component, DB).
- [ ] Every element's responsibility is understood.
- [ ] Technology is shown where useful (e.g., FastAPI, SQLite).
- [ ] Acronyms are expanded or linked.
- [ ] Every arrow has a labelled intent.
- [ ] Arrow direction matches the label.
- [ ] Protocol/technology is labelled where relevant (HTTPS, SQL, task, file).
- [ ] No unexplained colours or shapes.

---

## 3. View Consistency

- [ ] Same names used across context, container, component, and deployment views.
- [ ] Every container appears in at least one flow/scenario.
- [ ] Every domain entity in logical view exists in the data model.
- [ ] Process view explains concurrency, status transitions, and failure paths.
- [ ] Development view matches the actual repository layout.
- [ ] Physical view matches documented run/backup steps.
- [ ] Scenarios cover student, teacher, and admin.
- [ ] No view contradicts another (e.g., sync vs async).

---

## 4. ADR Review

For every ADR:

- [ ] Stable ID and accepted/superseded status.
- [ ] Context explains the problem and constraints.
- [ ] Decision is stated in one sentence.
- [ ] Alternatives are listed with why they were rejected.
- [ ] Positive and negative consequences are recorded.
- [ ] Compliance check says how to verify it in code/review.
- [ ] Superseded ADRs link to their replacements; history preserved.
- [ ] Decision backlog has owner/trigger for open items.

---

## 5. Quality Attribute Fitness Functions

| ID | Fitness check | Passing condition |
|---|---|---|
| QA-01 | Cross-student upload test | 0 wrong-student acceptances |
| QA-02 | Digit accuracy test | ≥98% clean, ≥95% mobile |
| QA-03 | Low-confidence rejection test | 100% rejected, none guessed |
| QA-04 | Upload timing smoke test | ≤10 s median |
| QA-05 | Config-change regression test | Weight change alters results without code edit |
| QA-06 | Two-teacher isolation test | 0 cross-teacher reads |
| QA-07 | Audit coverage test | All critical actions logged |
| QA-08 | Workbook diff test | Sheet/column structure matches reference |
| QA-09 | Clean-clone run test | Backend + frontend start |
| QA-10 | Swap test (stub) | DB/OCR adapter replacement leaves API intact |

- [ ] All fitness checks have automated tests or documented manual drills.
- [ ] Results recorded before each milestone sign-off.

---

## 6. Anti-Pattern Guard

- [ ] No decision is "we'll decide later" without a trigger.
- [ ] No decision exists only in chat/email.
- [ ] No diagram uses unexplained notation.
- [ ] No requirement is solved by client-side-only logic.
- [ ] No component owns two unrelated responsibilities.
- [ ] No synchronous chain forces UI to wait on OCR when task switching is expected.
- [ ] No duplicated formula definition outside `PRD_FORMULAS.md`.

---

## 7. Milestone Gate

Before marking a milestone done:

- [ ] Affected views updated.
- [ ] Affected ADRs still valid or superseded.
- [ ] Fitness checks for affected ASRs pass.
- [ ] Diagram review checklist passes for changed diagrams.
- [ ] PRD/TRD checklists pass.
- [ ] Risks and decision backlog reviewed.
- [ ] Next milestone architectural prerequisites confirmed.

---

## 8. Release Gate

- [ ] All P0 ASRs satisfied with evidence.
- [ ] All accepted ADRs implemented or explicitly deferred with owner.
- [ ] Deployment view matches the actual deployed setup.
- [ ] Backup/restore drill completed.
- [ ] Architecture docs version updated.

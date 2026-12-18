# TRD Research Notes — Rules and Features for a Best, Efficient TRD

**Prepared:** 2026-12-16  
**Purpose:** Record the best-practice rules researched before writing `TRD.md`, and show exactly how they were applied. Mirrors [PRD_RESEARCH_NOTES.md](./PRD_RESEARCH_NOTES.md).

---

## 1. Research Method

Built-in web search failed with `HTTP 402`, so pages were fetched directly.

Attempted and unavailable:

- ProductPlan — Technical Requirements Document glossary (404)
- TutorialsPoint — Software Requirements Specification (404)

Sources successfully read:

1. Wikipedia — [Specification (technical standard)](https://en.wikipedia.org/wiki/Specification_(technical_standard)) (redirect from *Technical specification*)
2. Wikipedia — [Software design description](https://en.wikipedia.org/wiki/Software_design_description) (IEEE 1016 viewpoints)
3. Wikipedia — [Software requirements specification](https://en.wikipedia.org/wiki/Software_requirements_specification)
4. Wikipedia — [Functional specification](https://en.wikipedia.org/wiki/Functional_specification)
5. Visual Paradigm — [What is Software Requirements Specification?](https://www.visual-paradigm.com/guide/requirements-management/what-is-software-requirements-specification/)

---

## 2. Rules Extracted

### R1 — Separate requirement spec from design spec

- Wikipedia/Specification: a **requirement specification** states what must be satisfied; a **design/product specification** describes the solution.
- Functional spec describes inputs and system responses.

**Applied:** `TRD.md` is a technical **requirements** document (testable `TR-xx` items). Solution details live in `TRD_ARCHITECTURE.md` and other appendices. PRD stays product-focused; TRD stays implementation-focused.

### R2 — Include document control metadata

- Wikipedia/Specification: title, identifier, revision date, responsible owner, scope, terminology, references, change record, approvals.

**Applied:** `TRD.md` header has version, status, last updated, owner, source docs, and linked specs.

### R3 — State scope, terminology, and intended use

- Wikipedia/Specification: philosophical significance, scope, intended use, definitions/abbreviations.

**Applied:** Section 1 purpose, Section 2 principles, Section 3 system context, Section 8 flows.

### R4 — Test methods and acceptance are part of a good spec

- Wikipedia/Specification: include test methods for every specified characteristic, acceptance testing, performance targets and tolerances.

**Applied:** Every TR row has a **Verified by** column; Section 7 gives numeric targets; [TRD_CHECKLIST.md](./TRD_CHECKLIST.md) gates release.

### R5 — Security, quality, and environmental requirements must be explicit

- Wikipedia/Specification: security considerations, quality control/assurance, environmental considerations.

**Applied:** TR-21…TR-25, Section 9 risks, Section 7 NFRs, dedicated [TRD_SECURITY.md](./TRD_SECURITY.md).

### R6 — Design description needs data, architecture, interface, and procedural views

- Wikipedia/SDD: data-driven design, architecture design, interface design, procedural design.

**Applied:** Split appendices:
- data → [TRD_DATA_MODEL.md](./TRD_DATA_MODEL.md)
- architecture → [TRD_ARCHITECTURE.md](./TRD_ARCHITECTURE.md)
- interface → [TRD_API.md](./TRD_API.md)
- procedural → [TRD_OCR_ML.md](./TRD_OCR_ML.md) and calculation flow in `TRD.md §8`

### R7 — Use viewpoints, not one giant diagram

- Wikipedia/SDD + IEEE 1016: context, composition, logical, dependency, information, interface, interaction, state dynamics, algorithm, resource viewpoints.

**Applied:** TRD uses a context diagram, component table, module tree, state machine, sequence flows, ER-style data model, and API contracts instead of one monolithic design section.

### R8 — Traceability and references prevent ambiguity

- Wikipedia/Specification: references/citations for traceability and clarity.
- Visual Paradigm/Wikipedia SRS: requirements should be traceable and verifiable.

**Applied:** TR IDs → PRD FR IDs → checklist items → test names. Links to PRD, formula spec, and source workbook.

### R9 — Verification vs validation

- Wikipedia/Specification: compliance with a spec does not prove fitness for use; validation of suitability is necessary.

**Applied:** Separate parity tests (verification against workbook) from demo/usability acceptance (PRD release criteria).

### R10 — Out-of-spec handling must be defined

- Wikipedia/Specification: provisions for rejection, reinspection, corrective measures.

**Applied:** Rejection codes, `BLOCKED` calculation status, and re-upload flow are first-class requirements, not edge cases.

### R11 — Change control and living docs

- Wikipedia/Specification: change record, revision designation, responsible office.
- Visual Paradigm: SRS evolves with the project.

**Applied:** Version header, open-decisions table with revisit triggers, Definition of Technically Done requiring doc updates.

### R12 — Avoid over-prescription in requirements

- Wikipedia/Specification: performance-based specs state outcomes; prescriptive specs state exact characteristics. Good specs use both deliberately.

**Applied:** TRD states outcomes (≤10 s, ≥95% accuracy, zero cross-student acceptance) and uses prescriptive choices only where the college/user already decided them (Python backend, React front end, workbook format).

---

## 3. Features That Make This TRD Efficient

| Feature | Why it helps | Used in |
|---|---|---|
| Status metadata table | Instant doc control | `TRD.md` header |
| Stable `TR-xx` IDs | Traceability to code/tests | `TRD.md §6`, checklist |
| `Verified by` column | Forces testability | Every requirement table |
| Principles (`T-Px`) | Resolves design arguments quickly | `TRD.md §2` |
| System context + boundaries | Prevents scope confusion | `TRD.md §3` |
| Decision table with rationale | Records why, not just what | `TRD.md §4` |
| Component ownership matrix | Removes duplicated responsibility | `TRD.md §5` |
| Split appendices | Main doc stays scannable | All `TRD_*` files |
| Numeric NFRs | Objective release decision | `TRD.md §7` |
| Pipeline flows | Shared mental model | `TRD.md §8` |
| Risk → mitigation table | Early hazard removal | `TRD.md §9` |
| TR coverage per milestone | Progress tracking | `TRD.md §10` |
| Open decisions with defaults | Unblocks work without hiding uncertainty | `TRD.md §11` |
| Research notes | Reproducible doc quality | This file |

---

## 4. Quality Rules Applied to This Project

1. **PRD = what/why; TRD = how/test.** No product goals repeated as technical requirements.
2. **Every P0 technical requirement is testable.**
3. **Security and anti-fraud are design constraints, not features added later.**
4. **Ambiguity gets a default + revisit trigger.**
5. **Detailed schemas/APIs/models live in appendices; main TRD stays one screen per section.**
6. **Formulas are referenced, not duplicated** — single source of truth is `PRD_FORMULAS.md`.
7. **Workbook anomalies are documented, not silently fixed.**

---

## 5. Maintenance Rules

- Update `TRD.md` when technology, boundaries, NFRs, or TR IDs change.
- Update `TRD_ARCHITECTURE.md` when module layout or flow changes.
- Update `TRD_DATA_MODEL.md` with every Alembic migration.
- Update `TRD_API.md` when contracts change; keep OpenAPI generated from code as the runtime source of truth.
- Update `TRD_SECURITY.md` when auth/QR/threat model changes.
- Update `TRD_OCR_ML.md` when model architecture, thresholds, or metrics change.
- Add decisions and rationale here if a default is overturned.

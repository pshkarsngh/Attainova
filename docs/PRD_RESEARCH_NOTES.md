# PRD Research Notes — Rules and Features for a Best, Efficient PRD

**Prepared:** 2026-12-16  
**Purpose:** Capture the best-practice rules researched before writing `PRD.md`, and show how they were applied.

---

## 1. Research Method

Built-in web search failed with `HTTP 402`, so authoritative pages were fetched directly.

Sources successfully read:

1. ProductPlan — Product Requirements Document glossary  
   https://www.productplan.com/glossary/product-requirements-document/
2. Wikipedia — Product requirements document  
   https://en.wikipedia.org/wiki/Product_requirements_document
3. Planio — How to write a lean PRD in 5 steps  
   https://plan.io/blog/one-pager-prd-product-requirements-document/
4. Halo Lab — How to write an effective PRD  
   https://www.halo-lab.com/blog/how-to-write-product-requirements-document

---

## 2. Rules Extracted from Research

### R1 — A PRD defines **what** and **why**, not **how**

- ProductPlan: PRD communicates required capabilities and may hint at implementation but must not dictate it.
- Wikipedia: PRD describes what the product should do and should avoid defining how.

**Applied:** `PRD.md` focuses on capabilities, goals, user stories, and acceptance criteria. Technical stack is listed as a constraint/dependency, not as design detail.

### R2 — Every feature needs a description, goal, and use case

- ProductPlan: each feature/capability should include description, goal, and use case; complex features get sub-items.

**Applied:** Section 8 of `PRD.md` has `ID | Feature | Priority | Goal served | Use case`.

### R3 — Include purpose, scope, personas, flows, requirements, and criteria

- ProductPlan typical outline: objective/goal, features, UX flow/design notes, system/environment requirements, assumptions/constraints/dependencies.
- Wikipedia typical components: title/author, purpose/scope, stakeholders, personas/use cases, functional/usability/technical/environmental/support/interaction requirements, assumptions, constraints, dependencies, milestones, evaluation plan and metrics.

**Applied:** `PRD.md` has purpose, goals, non-goals, users, scope, flow, screens, functional/NFR, assumptions/constraints/dependencies, metrics, milestones.

### R4 — Say what you are **not** doing

- Planio: defining non-goals is as important as defining goals; prevents distraction.

**Applied:** Section 4 `Non-Goals` and P1/P2 separation in Section 6.

### R5 — Keep it lean and living

- Planio: one-page PRD is enough when done well; document evolves.
- Halo Lab: a PRD is never complete; update daily/weekly; one page is often enough.

**Applied:** Main PRD is scannable with tables; detailed rules split into `PRD_FORMULAS.md`, `PRD_CHECKLIST.md`, and existing `PROJECT_REQUIREMENTS.md`.

### R6 — Set release criteria across five dimensions

- Planio: functionality, usability, reliability, performance, supportability.

**Applied:** Section 17 of `PRD.md` uses exactly those five dimensions.

### R7 — Plan timeline by constraints, not fixed dates

- Planio: build timeline around constraints and realistic sprints rather than rigid dates.

**Applied:** Milestones use constraint-based ranges (1–2 weeks, 2–4 weeks), plus an overall MVP range.

### R8 — Add requirement traceability

- Planio: map features to goals so teams understand impact of adding/cutting features.

**Applied:** Feature table includes `Goal served`; user stories map to outcomes; acceptance criteria map to features.

### R9 — stakeholder review and explicit feedback asks

- Planio: share PRD with stakeholders; ask whether assumptions are correct and what constraints are missing.
- ProductPlan: PRD is reviewed by product team, business stakeholders, engineering, UX, QA.

**Applied:** Open Questions and Defaults section makes assumptions reviewable.

### R10 — Avoid common PRD problems

- Wikipedia common problems: user misunderstanding, incomplete/inaccurate info, unclear communication, unrealistic timelines.

**Applied:**
- User misunderstanding → personas and user stories.
- Incomplete info → formula spec and checklist.
- Unclear communication → IDs and acceptance criteria.
- Unrealistic timelines → ranges and constraints.

### R11 — Include risks, analytics, and future iterations

- Halo Lab: include potential risks, analytics, future roadmap/iterations.

**Applied:** Success Metrics, Risks and Mitigations, P0/P1/P2 scope.

### R12 — PRD is a guide, not a contract for every pixel

- ProductPlan: UX flow guidance, not pixel-perfect wireframes.
- Planio: describe interactions without prescribing definite solution.

**Applied:** Key screens and flow listed; no detailed UI mockups in main PRD.

---

## 3. Features That Make This PRD Efficient

| Feature | Why it helps | Used in |
|---|---|---|
| One-line pitch | Instant shared understanding | PRD §1 |
| Goal IDs | Traceability to metrics | PRD §3 |
| Non-goals | Prevents scope creep | PRD §4 |
| Persona table | Keeps user perspective | PRD §5 |
| P0/P1/P2 | Prioritization without long debate | PRD §6 |
| Given/When/Then criteria | Testable requirements | PRD §7 |
| Feature→goal mapping | Impact analysis | PRD §8 |
| Lean flow diagram | Fast onboarding | PRD §9 |
| Requirement IDs | Review and test tracking | PRD §10 |
| Measurable metrics | Objective release decision | PRD §12 |
| Assumptions/constraints/dependencies | Surfaces hidden blockers | PRD §13–15 |
| Risk table | Early mitigation | PRD §16 |
| Five-dimension release criteria | Balanced readiness check | PRD §17 |
| Constraint-based timeline | Realistic planning | PRD §18 |
| Definition of Done | Consistent completion standard | PRD §20 |
| Split appendices | Keeps main doc readable | All files |

---

## 4. Quality Rules Applied to This Project

1. **Business first, code second:** The PRD explains student/teacher/admin outcomes before implementation.
2. **Every P0 feature has a user story and acceptance criterion.**
3. **Fraud rules are non-negotiable P0 requirements.**
4. **Calculations are treated as a spec, not an implementation detail.**
5. **Anything ambiguous gets a default plus an open-question entry.**
6. **Details live in linked files so the main PRD stays usable.**
7. **Metrics are measurable, not aspirational.**
8. **Release criteria are explicit so "done" is not subjective.**

---

## 5. How to Maintain These PRD Files

- Update `PRD.md` when goals, scope, or acceptance criteria change.
- Update `PRD_FORMULAS.md` only from the verified college workbook.
- Update `PRD_CHECKLIST.md` when release rules change.
- Add a `Decision Log` entry here if a default is overturned by the college.
- Review PRD before each milestone start and after each milestone demo.

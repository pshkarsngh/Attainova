# Architecture Research Notes — Rules and Features for a Best, Efficient Architecture Document

**Prepared:** 2026-12-16  
**Purpose:** Record best-practice rules researched before writing `ARCHITECTURE.md`, and show how each was applied. Mirrors [PRD_RESEARCH_NOTES.md](./PRD_RESEARCH_NOTES.md) and [TRD_RESEARCH_NOTES.md](./TRD_RESEARCH_NOTES.md).

---

## 1. Research Method

Built-in web search failed with `HTTP 402`, so authoritative pages were fetched directly.

Attempted and unavailable:

- `Wikipedia/Architecture_decision_record` (404 — the correct page is `Architectural_decision`)

Sources successfully read:

1. Wikipedia — [Software architecture](https://en.wikipedia.org/wiki/Software_architecture)
2. Wikipedia — [4+1 architectural view model](https://en.wikipedia.org/wiki/4%2B1_architectural_view_model)
3. Wikipedia — [Architectural decision](https://en.wikipedia.org/wiki/Architectural_decision)
4. Wikipedia — [ISO/IEC 42010](https://en.wikipedia.org/wiki/ISO/IEC_42010)
5. C4 model — [Official site](https://c4model.com/) and [diagram review checklist](https://c4model.com/diagrams/checklist)

---

## 2. Rules Extracted and Applied

### R1 — Architecture = structures + decisions + rationale

- Wikipedia/Software architecture: architecture is the set of structures needed to reason about the system; each structure has elements, relations, and properties. It also states architecture is a set of design decisions, not only models.

**Applied:** `ARCHITECTURE.md` documents structures (views) and links every structural choice to an ADR in `ARCHITECTURE_DECISIONS.md`.

### R2 — "Why is more important than how"; everything is a trade-off

- Wikipedia/Software architecture lists two fundamental laws of software architecture.

**Applied:** A-P1/A-P2 in `ARCHITECTURE.md`; every ADR records alternatives and consequences, not just the final choice.

### R3 — Architecture is driven by quality attributes, not only functionality

- Wikipedia/Software architecture: architecture is closely related to quality attributes (security, performance, maintainability, availability, etc.); architecturally significant requirements drive design.

**Applied:** Section 3 of `ARCHITECTURE.md` defines 10 ASRs as measurable quality-attribute scenarios, and Section 9 maps each to a tactic.

### R4 — Multiple stakeholder concerns need multiple views

- Wikipedia/Software architecture and ISO/IEC 42010: separation of concerns; architecture descriptions use views tied to viewpoints/stakeholders.

**Applied:** Section 2 stakeholder table + Section 8 view index; `ARCHITECTURE_VIEWS.md` holds the detailed views.

### R5 — 4+1 views: logical, process, development, physical, scenarios

- Wikipedia/4+1: four concurrent views plus scenarios that validate and identify architectural elements.

**Applied:** `ARCHITECTURE_VIEWS.md` has exactly those five sections; scenarios map to PRD user stories.

### R6 — C4 hierarchical abstractions and diagrams

- C4 model: software system → container → component → code, with supporting dynamic and deployment diagrams; notation/tool independent.

**Applied:** `ARCHITECTURE.md` has Level 1 context and Level 2 container diagrams; `ARCHITECTURE_VIEWS.md` has Level 3 component diagrams and points to TRD repo layout for Level 4.

### R7 — Diagrams must be reviewable

- C4 checklist: every diagram needs title, scope, legend, named elements, labelled arrows, clear technology on relationships, understood shapes/colours.

**Applied:** Mermaid diagrams have titles via section headings, named nodes, labelled arrows with protocol/intent, and explicit legends in `ARCHITECTURE_CHECKLIST.md §2`.

### R8 — ADRs are lightweight, immutable records close to code

- Wikipedia/Architectural decision: ADRs summarize decision + reasoning; if a decision changes, keep the original and write a new one. Define done = evidence, criteria, agreement, documentation, realization/review.

**Applied:** `ARCHITECTURE_DECISIONS.md` uses stable ADR IDs with status, context, decision, alternatives, consequences, and compliance checks; changes require new ADRs.

### R9 — Decision identification, making, documentation, enactment

- Wikipedia/Architectural decision: maintain a decision backlog; define ready (stakeholders, timing, alternatives, criteria, template); enforce decisions via coding style/reviews.

**Applied:** ADR §14 decision backlog with triggers; compliance checks in each ADR; review checklist enforces decisions in code reviews.

### R10 — Architecture evaluation and evolution are continuous

- Wikipedia/Software architecture: architecture analysis, synthesis, evaluation, evolution; use fitness functions to keep architecture in check.

**Applied:** ASR fitness checks in `ARCHITECTURE_CHECKLIST.md`, risk/evolution table in `ARCHITECTURE.md §12`, milestone gates.

### R11 — Distinguish architecture from architecture description

- ISO/IEC 42010: strict distinction between architectures and architecture descriptions; standardizes terms and conceptual foundation.

**Applied:** This document is explicitly an architecture **description**; it does not claim the running system automatically conforms — the checklist verifies conformance.

### R12 — Avoid analysis paralysis and forgotten decisions

- Wikipedia/Software architecture anti-patterns: delayed decisions, undocumented decisions remembered via email.

**Applied:** Open decisions have defaults and revisit triggers (no blocking); all decisions live in one linked file.

---

## 3. Features That Make This Architecture Doc Efficient

| Feature | Why it helps | Used in |
|---|---|---|
| Stakeholder-concern table | Ensures no audience is ignored | `ARCHITECTURE.md §2` |
| ASR scenario format | Makes quality goals measurable | `ARCHITECTURE.md §3` |
| Principle IDs | Speeds design debates | `ARCHITECTURE.md §4` |
| C4 L1/L2 in main doc | Gives instant whole-system picture | `ARCHITECTURE.md §5–6` |
| 4+1 index | Prevents one giant unreadable doc | `ARCHITECTURE.md §8` |
| Tactic mapping | Connects goals to mechanisms | `ARCHITECTURE.md §9` |
| ADR summary table | Decision traceability | `ARCHITECTURE.md §10` |
| Split views appendix | Detail without clutter | `ARCHITECTURE_VIEWS.md` |
| Mermaid diagrams | Reviewable, version-controlled visuals | Both docs |
| Decision backlog with triggers | Deferred work stays visible | `ARCHITECTURE_DECISIONS.md §14` |
| Fitness-function checklist | Continuous architecture guard | `ARCHITECTURE_CHECKLIST.md` |

---

## 4. Quality Rules Applied to This Project

1. **Architecture ≠ requirements ≠ implementation.** Three linked doc families with clear boundaries.
2. **No diagram without a labelled relationship.**
3. **No structural choice without an ADR.**
4. **No quality goal without a measurable response.**
5. **Deferred decisions are documented with triggers, not hidden.**
6. **Formulas have one source of truth** (`PRD_FORMULAS.md`); architecture only references it.
7. **Views cross-reference each other by stable IDs.**

---

## 5. Maintenance Rules

- Update `ARCHITECTURE.md` when stakeholders, ASRs, containers, or principles change.
- Update `ARCHITECTURE_VIEWS.md` when component boundaries, flows, or deployment topology change.
- Add a new ADR when a decision changes; never rewrite an accepted ADR.
- Update this notes file only when research sources or applied rules change.
- Run the checklist before each milestone demo and before release.

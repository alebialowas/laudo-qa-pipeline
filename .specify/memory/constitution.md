<!--
Sync Impact Report
- Version: 1.1.0 ← 1.0.0
- Amended: Principle II — Jev gate via OpenRouter model `typesafe/jev-1.13` (no TypeSafe `/v1/systemone` direct; no TYPESAFE_API_KEY for gate). Principle IV/VI — shared OPENROUTER_API_KEY for gate + correction; correction default `openai/gpt-6-luna`.
- Impact: specs/001-laudo-text-qa plan, research, contracts, spec FR-004, feature.json, quickstart, data-model model_ids
- Scope: Laudo QA Pipeline — text-only quality gate for radiology report findings/impression (pt-BR); no clinical diagnosis from images
- Language: Spec Kit artifacts MUST be English; stakeholder chat MAY be Portuguese
-->

# Constitution — Laudo QA Pipeline

This document governs the Spec Kit for a **text-only** quality-assurance pipeline for radiology report text (`findings` + `impression`, language `pt-BR`). The product evaluates structural completeness, contradictions, laterality conflicts, residual template junk, Portuguese grammar quality, and ambiguity that blocks safe *text* clinical reading — then aggregates to labels `certo` | `revisao` | `errado` and optionally suggests corrections.

**Target repository (when published):** private `github.com/alebialowas/laudo-qa-pipeline`. Secrets, API keys, and any real PHI MUST NOT be committed.

## Core Principles

### I. Text Quality Only — Never Clinical Diagnosis from Images (NON-NEGOTIABLE)

The pipeline operates on **report text only**. It MUST NOT accept images as clinical input for diagnosis, and MUST NOT produce or imply a clinical diagnosis from imaging.

- Input shape is text fields only: optional `id`, optional `modality`, required `findings`, required `impression`, `language: "pt-BR"`.
- Fixtures MUST be synthetic or de-identified only. Real PHI in fixtures is forbidden.
- Output labels and suggestions are **text quality / consistency** signals — never a signed clinical release, diagnosis, or imaging interpretation substitute.

**Rationale:** clinical diagnosis and imaging interpretation are out of scope and unsafe for this personal experiment; PHI fixtures create compliance and trust risk.

### II. Jev via OpenRouter Is the Quality Gate

All quality questions run through **Jev** served over **OpenRouter** with model pin **`typesafe/jev-1.13`**.

- Calls MUST use OpenRouter with auth **`OPENROUTER_API_KEY`** only. **`TYPESAFE_API_KEY` is out of the gate path** (no TypeSafe `POST /v1/systemone` direct).
- Question types used: Choice, Score, Noul — application-facing semantics as in domain pack; do not invent undocumented OpenRouter/TypeSafe wire fields.
- State for Jev: concatenate Achados (findings) + Impressão (impression), plus modality when present.
- Correction uses the same OpenRouter provider with a **different** model (`openai/gpt-6-luna` by default).
- Mocks MUST work without any API key. Live calls remain blocked until explicitly authorized.

**Rationale:** Alexandre decision 2026-09-28 — single provider, two models; comparable pin via OpenRouter model id.

### III. Aggregation Labels Are Code-Side; Thresholds After Calibration

Labels `certo` | `revisao` | `errado` are computed **in application code**, not by Jev itself.

- Aggregation rules (domain v0):
  - `errado` if any of Q_CONTRA / Q_LAT / Q_RESID / Q_AMB ≥ `limiar_noul` OR Q_GRAM ≤ `limiar_gram` OR Q_ACTION = `corrigir`
  - `revisao` if low confidence on any critical key OR Q_ACTION = `revisar` OR Q_STRUCT ≠ `completo`
  - else `certo`
- Numeric thresholds (`limiar_noul`, `limiar_gram`, confidence floors) are **`TBD_calib`**. Production MUST NOT hardcode uncalibrated thresholds.
- Production threshold values land only after **PT labeled calibration**.

**Rationale:** premature numeric cutoffs lock in wrong clinical-adjacent behavior; calibration on labeled Portuguese fixtures is required.

### IV. OpenRouter Correction Branch — Suggest Only, Never Sign/Release

An OpenRouter correction path MAY run **only** when the aggregate label is `errado` or `revisao`.

- Suggestions MUST cite quotes from the report text for each issue.
- The system MUST NOT invent findings or diagnoses not supported by the input text.
- The system MUST NEVER sign, release, or clinically authorize a report.
- OpenRouter access uses adapters + env `OPENROUTER_API_KEY` for both gate and correction (no invented wire fields).

**Rationale:** correction is an assistive draft for human editors; clinical responsibility stays with the human.

### V. Spec-Driven English Artifacts; Chat May Be Portuguese

Work follows Spec Kit phases: constitution → specify → (clarify) → plan → (checklist) → tasks → (analyze) → implement → converge.

- Spec Kit artifacts (constitution, specs, plans, tasks) MUST be **English**.
- Chat with the operator MAY be Portuguese.
- Domain package v0 locked from the Laudo QA Pipeline bot is Input for specify; do not silently expand scope.

**Rationale:** bilingual workflow without mixing languages inside durable specs.

### VI. Secrets and Repository Hygiene

- API keys (`OPENROUTER_API_KEY`), `.env` files, and credentials MUST stay out of git. Gate does not use `TYPESAFE_API_KEY`.
- Target publish repo is private **`alebialowas/laudo-qa-pipeline`** (personal experiment).
- Do not create or push the GitHub remote until an explicit publish/push phase.

**Rationale:** API keys and PHI-adjacent data commonly leak via casual commits.

### VII. No Invented External Schemas

Do not invent Hapvida tables, TypeSafe/Jev API fields, or OpenRouter request/response fields without documented sources.

- Prefer documented sources (OpenRouter model docs when available; historical TypeSafe/jevwiki only for answer-shape semantics retained in-app).
- When documentation is missing, record the gap in research/plan and use opaque adapters — do not fabricate schemas.

**Rationale:** invented fields break integrations and hide unknowns.

## Constraints

- No live calls to OpenRouter (gate or correction) during specify/plan unless explicitly authorized later; use mocks/fixtures for tests.
- Block: no real PHI fixtures (US processing / ZDR enterprise constraints).
- Aggregation thresholds remain `TBD_calib` until PT labeled calibration completes.
- This is a personal experiment under `alebialowas`; not a production clinical device.

## Governance

This constitution supersedes informal bot notes for this product. Amendments require an updated version, Sync Impact Report, and alignment of open specs/tasks.

**Version**: 1.1.0 | **Ratified**: 2026-09-28 | **Last Amended**: 2026-09-28

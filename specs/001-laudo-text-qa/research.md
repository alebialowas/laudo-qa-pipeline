# Research: 001-laudo-text-qa

**Date**: 2026-09-28  
**Feature**: Laudo Text QA Pipeline  
**Phase**: 0

## Purpose

Resolve Technical Context unknowns and lock integration patterns for Jev (TypeSafe), code-side aggregation (including critical-keys policy), OpenRouter adapter opacity, calibration placeholders, and PHI-safe fixtures — without inventing Hapvida tables or undocumented API fields.

---

## R1 — Language / package shape

- **Decision**: Python **3.11+** single package `laudo_qa` under `src/`, with CLI entry and optional thin FastAPI surface. pytest + fixture-driven tests.
- **Rationale**: Matches operator stack preference; Pydantic v2 fits ReportInput / Jev answer parsing; CLI-first keeps demos free of server boilerplate while FastAPI remains additive for local HTTP.
- **Alternatives considered**:
  - Pure CLI only — acceptable but loses easy TestClient contract tests for HTTP; optional FastAPI retained.
  - Notebook-only — rejected (poor packaging, secrets hygiene).
  - Separate microservices for Jev vs aggregation — rejected (overkill for personal experiment).

---

## R2 — Jev gate via OpenRouter (Alexandre 2026-09-28)

- **Decision (current)**: Quality gate calls **OpenRouter** with model id **`typesafe/jev-1.13`**, auth **`OPENROUTER_API_KEY` only**. Do **not** call TypeSafe `POST /v1/systemone` and do **not** use `TYPESAFE_API_KEY` for the gate. Correction remains OpenRouter model **`openai/gpt-6-luna`** (same key, different model). Application still builds seven questions (`noul` / `choice` / `score`) and maps answers into the same shapes used for aggregation. OpenRouter **wire** JSON is adapter-private until a documented source is cited (constitution VII — opaque adapter).
- **Application-facing answer shapes retained**:
  - **Noul**: `{ type, noul }` — **no `confidence` field**
  - **Choice**: `{ type, choice, probabilities, confidence }`
  - **Score**: `{ type, score, legend, probabilities, confidence }`
- **Rationale**: Operator decision — single provider, two models; simpler secrets (one key); comparable pin via OpenRouter model id.
- **Alternatives considered / superseded**:
  - TypeSafe-direct `POST /v1/systemone` + `TYPESAFE_API_KEY` + pin `jev-1.13.0` — **superseded 2026-09-28**.
  - Alias `jev-latest` — rejected (pin moves).
  - Inventing OpenRouter wire fields — rejected (constitution VII); keep opaque until docs exist.
  - Seven separate HTTP calls — rejected; one logical `questions` map per gate call.

### State construction

- **Decision**: `state` is a **string** concatenating labeled sections: `Achados:\n{findings}\n\nImpressão:\n{impression}` and, when modality present, append `\n\nModalidade:\n{modality}`.
- **Rationale**: Spec FR-005; plain string is the documented primary `state` form for text.
- **Alternatives considered**: Structured object `state` — allowed by API but unnecessary for v0; string keeps fixtures simple.

### Q_GRAM Score scale (domain 1–5 vs TypeSafe 0-based criteria)

- **Decision**: Build Score `criteria` as an **ordered array of 5 level descriptions** (TypeSafe indices 0…4). Domain Portuguese quality labels map as: index 0 = severe sense-changing (domain **1**), …, index 4 = clean (domain **5**). Aggregation compares **`domain_gram = score + 1`** against `limiar_gram` (`TBD_calib`) so FR language “Score 1–5” stays intact.
- **Rationale**: TypeSafe Score criteria are 0-indexed arrays; domain package speaks 1–5. Explicit conversion avoids silent off-by-one in calibration.
- **Alternatives considered**: Calibrate `limiar_gram` on raw 0–4 TypeSafe score — workable but mismatches FR wording; rejected for clarity.

---

## R3 — Aggregation rules and critical-keys lock

- **Decision**: Labels computed only in application code with this precedence:

  1. **`errado`** if any of:
     - `Q_CONTRA` / `Q_LAT` / `Q_RESID` / `Q_AMB` **noul** ≥ `limiar_noul` (`TBD_calib`)
     - `domain_gram` ≤ `limiar_gram` (`TBD_calib`)
     - `Q_ACTION.choice` == `corrigir`
  2. Else **`revisao`** if any of:
     - **Low confidence on any key in the critical-keys set** (see lock below)
     - `Q_ACTION.choice` == `revisar`
     - `Q_STRUCT.choice` ≠ `completo`
  3. Else **`certo`**

### Critical-keys lock (plan-time, from domain owner)

**Confidence-critical keys** (low confidence → `revisao`):

`Q_CONTRA`, `Q_LAT`, `Q_RESID`, `Q_AMB`, `Q_GRAM`, `Q_ACTION`

**Explicitly excluded from the confidence-critical list**: `Q_STRUCT`.

- **Why**: `Q_STRUCT` already routes to `revisao` when choice ≠ `completo`. Do **not** also treat low `Q_STRUCT.confidence` as a separate critical-key trigger (would double-count / change semantics when choice is `completo` but confidence is low).
- **Document clearly**: Structural incompleteness is handled solely by the `Q_STRUCT ≠ completo` branch; confidence floors apply only to the six keys listed above.

### Low-confidence semantics by answer type

| Key type | How “low confidence” is evaluated |
|---|---|
| Choice (`Q_ACTION`) / Score (`Q_GRAM`) | `confidence < confidence_floor` (`TBD_calib`) |
| Noul (`Q_CONTRA`, `Q_LAT`, `Q_RESID`, `Q_AMB`) | TypeSafe Noul has **no** `confidence`. Treat as low-confidence when `abs(noul - 0.5) ≤ noul_uncertainty_halfwidth` (`TBD_calib`) — mid-band uncertainty. |

- **Rationale**: Matches documented TypeSafe shapes; keeps thresholds out of production hardcodes; encodes domain lock without inventing Jev fields.
- **Alternatives considered**:
  - Putting `Q_STRUCT` in critical keys — **rejected** (domain lock; double-count with ≠`completo`).
  - Ignoring Noul uncertainty — **rejected** (would leave Noul critical keys without a confidence path despite being listed).
  - Hardcoding limiar numbers — **rejected** (constitution III / FR-009).

### Boundary inclusivity

- **Decision**: Inclusive comparisons (`≥ limiar_noul`, `≤ limiar_gram`, `≤ noul_uncertainty_halfwidth`, `< confidence_floor`) are the **provisional** rule for tests; final inclusive/exclusive policy is recorded when PT labeled calibration completes.
- **Rationale**: Spec edge case defers boundary policy to calibration; tests must state which convention they use.

### Fail-closed

- **Decision**: Missing/invalid answer for a required key → do not emit `certo`; raise/return explicit error or force `revisao` path with `keys_fired` noting schema failure (prefer explicit error for HTTP/transport failures; prefer `revisao` for partial schema gaps when operator opts fail-soft). Default v0: **transport errors fail hard**; **schema-incomplete answers fail closed to `revisao`** when at least one valid answer exists, else error.
- **Rationale**: Spec edge cases; never invent scores.

---

## R4 — OpenRouter correction adapter

- **Decision**: Define an opaque `CorrectionAdapter` Protocol in-repo: `suggest(report, keys_fired, scores, label) -> CorrectionSuggestion | None`. Implementation reads `OPENROUTER_API_KEY` from env. **Do not invent** OpenRouter request/response JSON fields in contracts until a documented source exists; contract documents the **application-facing** interface and prompt skeleton only.
- **Branch rule**: Invoke only when aggregate label is `errado` or `revisao` and correction is enabled. Never on `certo`. Never set clinical signed/released flags.
- **Suggestion shape (app-level)**: `{ issues: [{ key, quote, fix }], rewritten_findings?, rewritten_impression? }` — adapter maps vendor payload conservatively into this shape; empty/missing quote → mark adapter/prompt failure for that issue.
- **Rationale**: Constitution IV/VII; FR-010–FR-012; no local OpenRouter API doc yet.
- **Alternatives considered**:
  - Embedding raw OpenRouter chat schema in contracts — **rejected** (would invent fields).
  - Running correction on `certo` “for polish” — **rejected** (FR-010 / SC-003).

---

## R5 — Calibration config and logging

- **Decision**: `CalibrationConfig` fields are placeholders: `limiar_noul`, `limiar_gram`, `confidence_floor`, `noul_uncertainty_halfwidth`, all typed as optional floats with sentinel/`None` meaning **unset (`TBD_calib`)**. Production entrypoints MUST refuse to run with unset thresholds unless `allow_uncalibrated=True` is explicitly set for lab/demo (tests use explicit doubles). Each run emits `CalibrationLog`: `{ label, scores, keys_fired, suggestion, model_ids }`.
- **Rationale**: FR-009, FR-013, SC-006, SC-007.
- **Alternatives considered**: Shipping guessed defaults (e.g. 0.7) in production — **rejected**.

---

## R6 — Fixtures, PHI, US processing

- **Decision**: All fixtures under `tests/fixtures/` are synthetic or de-identified Portuguese laudo text. No real PHI. Note **TypeSafe US processing / ZDR enterprise constraints** reinforce the ban — do not send real PHI even in authorized live tests later without a separate compliance decision. Fixture audit test scans for obvious PHI patterns / forbids `fixtures/raw-phi/`.
- **Rationale**: Constitution I; FR-003; SC-005; operator lock.
- **Alternatives considered**: Using de-identified production extracts without review — **rejected** for v0.

---

## R7 — Secrets and publish

- **Decision**: `.env.example` documents `OPENROUTER_API_KEY` (and optional `OPENROUTER_MODEL` / `OPENROUTER_JEV_MODEL`) only for the gate+correction path. `TYPESAFE_API_KEY` is not required for the gate. Real keys never committed.
- **Rationale**: Constitution VI; FR-015.

---

## R8 — No Hapvida schemas

- **Decision**: v0 has **zero** Hapvida / Unity Catalog / accession tables. Input is `ReportInput` only.
- **Rationale**: Constitution VII; FR-014; operator lock (“no invented Hapvida tables”).

---

## Resolved NEEDS CLARIFICATION checklist

| Item | Resolution |
|---|---|
| Language/stack | Python 3.11+ package + pytest (+ optional FastAPI) |
| Jev endpoint/fields | Documented SystemOne request/response (R2) |
| Aggregation critical keys | Locked six keys; Q_STRUCT excluded from confidence list (R3) |
| Noul confidence | Mid-band uncertainty via TBD_calib halfwidth (R3) |
| Q_GRAM scale | domain = typesafe_score + 1 (R2) |
| OpenRouter schema | Opaque adapter; app-level suggestion shape only (R4) |
| Thresholds | TBD_calib config placeholders (R5) |
| PHI / US processing | Synthetic fixtures only (R6) |
| Hapvida | Out of scope (R8) |

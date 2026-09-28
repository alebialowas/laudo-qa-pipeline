# Data Model: 001-laudo-text-qa

**Date**: 2026-09-28  
**Feature**: Laudo Text QA Pipeline  
**Phase**: 1

## Overview

In-memory / API entities for a single text-only QA run. No persistent relational schema and **no Hapvida tables**. Persistence for calibration is optional JSONL (`CalibrationLog` records) under gitignored `data/`.

---

## Entities

### ReportInput

Text-only laudo payload accepted by the pipeline.

| Field | Type | Required | Constraints | Notes |
|---|---|---|---|---|
| `id` | string | no | opaque operator id | Not PHI-bearing by convention in fixtures |
| `modality` | string | no | free text / short code | Appended to Jev state when present |
| `findings` | string | **yes** | non-empty after strip | Achados |
| `impression` | string | **yes** | non-empty after strip | Impressão |
| `language` | string | **yes** | must be `"pt-BR"` for v0 | Other languages rejected/flagged unsupported |

**Validation rules**:
- Reject empty `findings` or `impression`.
- Reject/ignore image blobs or diagnosis-from-image request fields if present on the wire (text-only).
- Fixtures MUST be synthetic or de-identified (no real PHI).

**Relationships**: 1 ReportInput → 1 gate run → many JevQuestionResult (7) → 1 AggregateResult → 0..1 CorrectionSuggestion → 1 CalibrationLog.

---

### JevQuestionResult (view over TypeSafe answers)

Normalized per-key view used by aggregation. Source of truth for wire shape remains `contracts/jev-systemone.md`.

| Field | Type | Required | Notes |
|---|---|---|---|
| `key` | enum | yes | `Q_STRUCT` \| `Q_CONTRA` \| `Q_LAT` \| `Q_RESID` \| `Q_GRAM` \| `Q_AMB` \| `Q_ACTION` |
| `type` | enum | yes | `choice` \| `noul` \| `score` |
| `choice` | string \| null | when choice | e.g. `completo`/`parcial`/`ausente`; `aceitar`/`revisar`/`corrigir` |
| `noul` | float \| null | when noul | 0..1 |
| `score` | float \| null | when score | TypeSafe weighted score (0-based criteria indices) |
| `domain_gram` | float \| null | when Q_GRAM | `score + 1` (domain 1–5 scale) |
| `confidence` | float \| null | choice/score only | Noul → null (no TypeSafe confidence) |
| `probabilities` | map \| null | choice/score | passthrough for logging |
| `raw` | object | yes | original answer object (documented fields only) |

**Question catalog (builders)**:

| Key | Type | Criteria (summary) |
|---|---|---|
| `Q_STRUCT` | choice | `completo` \| `parcial` \| `ausente` |
| `Q_CONTRA` | noul | contradiction findings vs impression |
| `Q_LAT` | noul | laterality conflict D/E/bilateral |
| `Q_RESID` | noul | residual template junk vs conclusion |
| `Q_GRAM` | score | 5 levels → domain 1–5 Portuguese quality |
| `Q_AMB` | noul | ambiguity blocking safe *text* clinical reading |
| `Q_ACTION` | choice | `aceitar` \| `revisar` \| `corrigir` |

---

### CalibrationConfig

Threshold placeholders — **never** ship uncalibrated production hardcodes.

| Field | Type | Default | Notes |
|---|---|---|---|
| `limiar_noul` | float \| null | `null` (`TBD_calib`) | Noul ≥ this → contributes to `errado` |
| `limiar_gram` | float \| null | `null` (`TBD_calib`) | domain_gram ≤ this → `errado` |
| `confidence_floor` | float \| null | `null` (`TBD_calib`) | Choice/Score confidence below → `revisao` for critical keys |
| `noul_uncertainty_halfwidth` | float \| null | `null` (`TBD_calib`) | \|noul−0.5\| ≤ halfwidth → low-confidence for Noul critical keys |
| `allow_uncalibrated` | bool | `false` | Lab/demo escape hatch only |

**Production rule**: If any required threshold is `null` and `allow_uncalibrated` is false → refuse to aggregate for production entrypoints.

---

### AggregateResult

Code-side label outcome.

| Field | Type | Required | Notes |
|---|---|---|---|
| `label` | enum | yes | `certo` \| `revisao` \| `errado` |
| `keys_fired` | list[string] | yes | Keys that contributed to non-certo path (and/or all evaluated keys — see aggregation contract) |
| `scores` | object | yes | Normalized scores/choices/nouls/confidences for logging |
| `reasons` | list[string] | yes | Machine-readable reason codes (e.g. `noul_ge_limiar:Q_CONTRA`, `struct_ne_completo`, `low_confidence:Q_GRAM`) |
| `config_fingerprint` | string | yes | Hash/id of CalibrationConfig values used (or `TBD_calib`) |

#### Aggregation state transitions

```text
[Jev answers + CalibrationConfig]
        │
        ▼
   errado predicates? ──yes──► label=errado
        │ no
        ▼
   revisao predicates? ──yes──► label=revisao
        │ no
        ▼
   label=certo
```

**Critical-keys lock** (low confidence → `revisao` only for these):  
`Q_CONTRA`, `Q_LAT`, `Q_RESID`, `Q_AMB`, `Q_GRAM`, `Q_ACTION`  

**Not in confidence-critical list**: `Q_STRUCT` — routes to `revisao` only via `choice ≠ completo` (do not double-count confidence).

---

### CorrectionSuggestion

Optional OpenRouter-backed assistive draft (never a clinical signature).

| Field | Type | Required | Notes |
|---|---|---|---|
| `issues` | list[Issue] | yes | May be empty on adapter failure |
| `issues[].key` | string | yes | Usually a Jev key that fired |
| `issues[].quote` | string | yes | Non-empty cite from input text; empty → failure |
| `issues[].fix` | string | yes | Suggested textual fix |
| `rewritten_findings` | string \| null | no | Optional full rewrite |
| `rewritten_impression` | string \| null | no | Optional full rewrite |
| `clinically_signed` | bool | yes | **Always `false`** |
| `clinically_released` | bool | yes | **Always `false`** |
| `adapter_error` | string \| null | no | Populated on timeout/HTTP/parse failure |

**Branch**: Produced only when `AggregateResult.label` ∈ {`errado`, `revisao`} and correction enabled.

---

### CalibrationLog

Persisted/emitted run record for later PT labeled calibration.

| Field | Type | Required | Notes |
|---|---|---|---|
| `label` | enum | yes | Aggregate label |
| `scores` | object | yes | From AggregateResult |
| `keys_fired` | list[string] | yes | |
| `suggestion` | object \| null | yes | CorrectionSuggestion or null |
| `model_ids` | object | yes | e.g. `{ "jev": "typesafe/jev-1.13", "openrouter": "openai/gpt-6-luna" or null }` |
| `report_id` | string \| null | no | From ReportInput.id |
| `ts` | string | yes | ISO-8601 timestamp |

---

## Out of scope entities

- Hapvida / Unity Catalog / accession / patient tables — **none**
- Image / DICOM entities — **none**
- Clinical signature / release authorities — **none** (flags fixed false)

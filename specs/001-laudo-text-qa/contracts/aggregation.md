# Contract: Code-side aggregation (`certo` | `revisao` | `errado`)

**Feature**: 001-laudo-text-qa  
**Rule**: Labels are computed in application code — not by Jev alone. Thresholds are `TBD_calib` config placeholders.

## Inputs

- Seven `JevQuestionResult` values (keys `Q_STRUCT` … `Q_ACTION`)
- `CalibrationConfig` (`limiar_noul`, `limiar_gram`, `confidence_floor`, `noul_uncertainty_halfwidth`)

## Output

```json
{
  "label": "certo|revisao|errado",
  "keys_fired": ["Q_CONTRA"],
  "scores": {
    "Q_STRUCT": { "choice": "completo", "confidence": 0.9 },
    "Q_CONTRA": { "noul": 0.82 },
    "Q_LAT": { "noul": 0.1 },
    "Q_RESID": { "noul": 0.05 },
    "Q_GRAM": { "score": 3.0, "domain_gram": 4.0, "confidence": 0.8 },
    "Q_AMB": { "noul": 0.2 },
    "Q_ACTION": { "choice": "aceitar", "confidence": 0.75 }
  },
  "reasons": ["noul_ge_limiar:Q_CONTRA"],
  "config_fingerprint": "TBD_calib|test-double-v0"
}
```

## Deterministic rules (domain v0)

Evaluate in order:

### 1. `errado` if any

| Predicate | keys_fired / reason |
|---|---|
| `Q_CONTRA.noul ≥ limiar_noul` | `noul_ge_limiar:Q_CONTRA` |
| `Q_LAT.noul ≥ limiar_noul` | `noul_ge_limiar:Q_LAT` |
| `Q_RESID.noul ≥ limiar_noul` | `noul_ge_limiar:Q_RESID` |
| `Q_AMB.noul ≥ limiar_noul` | `noul_ge_limiar:Q_AMB` |
| `Q_GRAM.domain_gram ≤ limiar_gram` | `gram_le_limiar` |
| `Q_ACTION.choice == "corrigir"` | `action_corrigir` |

### 2. Else `revisao` if any

| Predicate | Notes |
|---|---|
| Low confidence on a **critical key** | See lock below |
| `Q_ACTION.choice == "revisar"` | `action_revisar` |
| `Q_STRUCT.choice != "completo"` | `struct_ne_completo` — **sole** Q_STRUCT path into revisao |

### 3. Else `certo`

## Critical-keys lock (low confidence → `revisao`)

**Included** (confidence-critical set):

- `Q_CONTRA`
- `Q_LAT`
- `Q_RESID`
- `Q_AMB`
- `Q_GRAM`
- `Q_ACTION`

**Excluded**: `Q_STRUCT`

`Q_STRUCT` already forces `revisao` when `choice ≠ completo`. It MUST NOT also appear in the confidence-critical list (no double-count: low `Q_STRUCT.confidence` with `choice == completo` does **not** alone force `revisao`).

### Low-confidence evaluation

| Keys | Condition (`TBD_calib`) |
|---|---|
| `Q_GRAM`, `Q_ACTION` (have TypeSafe `confidence`) | `confidence < confidence_floor` |
| `Q_CONTRA`, `Q_LAT`, `Q_RESID`, `Q_AMB` (Noul — no confidence field) | `abs(noul - 0.5) ≤ noul_uncertainty_halfwidth` |

Reason codes: `low_confidence:<KEY>` or `noul_uncertain:<KEY>`.

## Determinism

Identical answer vectors + identical `CalibrationConfig` ⇒ identical `label`, `reasons` (stable sort), and `keys_fired` (stable sort). Pure function; no I/O; no time dependence.

## Production threshold policy

- Config values remain unset (`null` / `TBD_calib`) until PT labeled calibration.
- Production entrypoints refuse unset thresholds unless `allow_uncalibrated=true` (lab/demo only).
- Tests inject explicit numeric doubles — those doubles MUST NOT be copied into production defaults.

## Fail-closed

- Transport failure: error; no synthetic label.
- Partial/invalid schema for a key: do not treat as `certo`; prefer `revisao` with reason `schema_incomplete:<KEY>` when fail-soft enabled, else error.

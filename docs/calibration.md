# Calibration workflow (`TBD_calib`)

**Feature**: `001-laudo-text-qa`  
**Audience**: operators preparing Portuguese (pt-BR) labeled calibration  
**Status**: thresholds remain **unset placeholders** until a labeled calibration gate completes

## What `TBD_calib` means

Production `CalibrationConfig` defaults are **all `None`**:

| Field | Production default | Role |
|---|---|---|
| `limiar_noul` | `None` (`TBD_calib`) | Noul ≥ limiar → contributes to `errado` |
| `limiar_gram` | `None` (`TBD_calib`) | domain_gram ≤ limiar → `errado` |
| `confidence_floor` | `None` (`TBD_calib`) | Choice/Score confidence below → `revisao` (critical keys) |
| `noul_uncertainty_halfwidth` | `None` (`TBD_calib`) | \|noul−0.5\| ≤ halfwidth → noul uncertainty → `revisao` |
| `allow_uncalibrated` | `false` | Lab/demo escape hatch only |

- **Do not invent production numeric thresholds.** Shipping guessed limiares is forbidden by the constitution / FR-009 / SC-006.
- Unit tests and the CLI `--mock-jev` path may inject **explicit test doubles**. Those numbers are **not** production defaults and must not be copied into `CalibrationConfig` field defaults.
- `CalibrationConfig().fingerprint()` returns `"TBD_calib"` while all thresholds are unset.
- Production entrypoints call `assert_ready_for_production()` and refuse to aggregate when thresholds are unset (unless `allow_uncalibrated=True` for lab/demo).

“Sair de TBD_calib” means enabling the **calibration path** (logs + labeled fixtures + this workflow) — **not** hardcoding limiares.

## PT labeled calibration gate

1. **Fixtures only**: synthetic / de-identified Portuguese radiology report text under `tests/fixtures/reports/`.
   - Labeled examples: `synthetic_certo.json`, `synthetic_revisao.json`, `synthetic_errado.json` (+ `synthetic_ok.json`).
   - Sidecar `tests/fixtures/reports/labels.json` maps filename → `certo|revisao|errado`.
   - Matching mocked Jev vectors live under `tests/fixtures/jev_responses/`.
2. **Run mocked pipeline** (no live OpenRouter / TypeSafe):
   ```bash
   laudo-qa run --fixture tests/fixtures/reports/synthetic_certo.json \
     --mock-jev --mock-response tests/fixtures/jev_responses/seven_answers_certo.json
   ```
3. **Collect `CalibrationLog` JSONL** (under gitignored `data/`, or structured stdout):
   - Required keys: `{ label, scores, keys_fired, suggestion, model_ids }`
   - Plus `report_id`, `ts` for reproduction.
   - Emitter: `src/laudo_qa/logging_calib.py`; pipeline attaches `result.calibration_log` on every completed run.
4. **Calibrate offline** against PT human labels (certo/revisao/errado) using logged scores — choose limiares, then set them explicitly in a **calibrated** config (still never invent numbers before this gate).
5. **Record** inclusive/exclusive boundary policy once calibrated (see research R4 / R5).

### Model pins (for `model_ids` reproducibility)

| Stage | Model id | Auth |
|---|---|---|
| Gate (Jev) | OpenRouter `typesafe/jev-1.13` | `OPENROUTER_API_KEY` |
| Correction | OpenRouter `openai/gpt-6-luna` | same key |

Live APIs stay **blocked** until explicitly authorized. US3 uses mocks/fixtures only.

## US processing / no real PHI

- TypeSafe / OpenRouter **US processing** and enterprise ZDR constraints reinforce: **never** put real PHI in fixtures or calibration corpora without a separate compliance decision.
- Fixture audit: `tests/unit/test_no_phi_fixtures.py` (SC-005).
- Forbidden: `tests/fixtures/raw-phi/`, real CPF/CNS/MRN shapes, “paciente real” dumps.
- `.gitignore` excludes `data/`, `.env`, and raw-PHI paths.

## Related files

| Path | Role |
|---|---|
| `src/laudo_qa/config.py` | `CalibrationConfig` placeholders |
| `src/laudo_qa/logging_calib.py` | `CalibrationLog` emitter (JSONL / stdout) |
| `src/laudo_qa/pipeline.py` | Attaches / optionally persists calibration log |
| `tests/fixtures/reports/` | Synthetic PT labeled fixtures |
| `tests/unit/test_calibration_config.py` | Asserts production defaults stay `None` |
| `specs/001-laudo-text-qa/data-model.md` | `CalibrationLog` shape |

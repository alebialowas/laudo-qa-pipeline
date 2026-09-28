# Quickstart: 001-laudo-text-qa

**Date**: 2026-09-28  
**Purpose**: Validate the feature design end-to-end with **mocked** Jev/OpenRouter — no live API calls, no real PHI.

## Prerequisites

- Python 3.11+
- Repo checkout on branch `001-laudo-text-qa`
- Read [plan.md](./plan.md), [data-model.md](./data-model.md), [contracts/](./contracts/)
- `.env` optional for live calls later; **not required** for this quickstart

## Setup (after implementation)

```bash
cd /path/to/laudo-qa-pipeline
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env   # keys stay empty / local-only for mocked path
```

## Validation scenarios

### V1 — Aggregation determinism (US1)

1. Load fixture Jev answer vectors from `tests/fixtures/jev_responses/`.
2. Inject explicit test `CalibrationConfig` doubles (not production defaults).
3. Run aggregation twice on the same vector.

**Expect**: Identical `label`, sorted `keys_fired`, sorted `reasons` (SC-002). Cover at least:

- `errado` via high Noul on a Q_CONTRA/Q_LAT/Q_RESID/Q_AMB
- `errado` via low `domain_gram`
- `errado` via `Q_ACTION=corrigir`
- `revisao` via `Q_STRUCT≠completo` (without requiring low Q_STRUCT confidence)
- `revisao` via low confidence on a **critical key** from the locked set
- `revisao` via Noul mid-band uncertainty on a critical Noul key
- `certo` when none of the above

Confirm `Q_STRUCT` is **not** treated as confidence-critical (low confidence + `completo` alone → still `certo` if nothing else fires).

```bash
pytest tests/unit/test_aggregation.py -q
```

### V2 — Jev request shape (US1)

Build questions for a synthetic `ReportInput` and assert the logical gate payload matches [contracts/jev-openrouter-gate.md](./contracts/jev-openrouter-gate.md): OpenRouter model `typesafe/jev-1.13`, seven keys, choice/noul/score types only; mocks without API key.

```bash
pytest tests/contract/test_jev_request_schema.py -q
```

### V3 — Pipeline mocked gate (US1)

Run pipeline with mocked SystemOne client returning a full seven-answer fixture.

**Expect**: AggregateLabel present; `model_ids.jev` logged; no OpenRouter call when label would be `certo`.

```bash
pytest tests/integration/test_pipeline_mocked.py -q
```

### V4 — OpenRouter branch (US2)

With mocked adapter and label `errado` or `revisao`: suggestion has quotes; `clinically_signed`/`clinically_released` are false. With label `certo`: adapter not invoked.

```bash
pytest tests/integration/test_pipeline_mocked.py -k openrouter -q
```

### V5 — No-PHI fixtures + calibration log (US3)

```bash
pytest tests/unit/test_no_phi_fixtures.py -q
```

**Expect**: Fixture audit passes; a sample run emits `CalibrationLog` keys `{label, scores, keys_fired, suggestion, model_ids}`; no production module embeds numeric limiar defaults outside test doubles / `TBD_calib` placeholders.

## CLI smoke (optional, post-implement)

```bash
laudo-qa run --fixture tests/fixtures/reports/synthetic_ok.json --mock-jev
```

**Expect**: Prints label + scores; exits 0.

## Live calls

**Blocked** until explicitly authorized. When authorized later: set `OPENROUTER_API_KEY` (gate model `typesafe/jev-1.13`, correction `openai/gpt-6-luna`), keep fixtures synthetic — still no real PHI. Do not use `TYPESAFE_API_KEY` for the gate.

## Success mapping

| Quickstart | Spec success criteria |
|---|---|
| V1 | SC-002, FR-007–FR-009 |
| V2 | SC-001, FR-004–FR-006 |
| V3 | SC-001, SC-007, SC-008 |
| V4 | SC-003, SC-004, SC-008, FR-010–FR-012 |
| V5 | SC-005, SC-006, SC-007, FR-003, FR-013 |

# Feature 002: Web mock UI

**Branch preference**: ship on `001-laudo-text-qa` (artifacts under `specs/002-web-mock-ui/`; code lands with Feature 001). Optional sibling branch `002-web-mock-ui` only if needed for PR hygiene — keep tips aligned with `main`.

## Summary

Simple browser form for synthetic pt-BR laudo text (`findings` + `impression`) that runs the **existing mocked** Jev gate + aggregation and displays the aggregate label. No live TypeSafe/OpenRouter. No PHI.

## User Story US1 (P1)

As a developer or reviewer in Codespaces, I want a light web form so I can paste synthetic findings/impression, click **Avaliar (mock)**, and see `certo` | `revisao` | `errado` without using the CLI.

### Acceptance

1. Form fields: required `findings`, `impression` (pt-BR); optional `modality`, `id`.
2. Action button runs the pipeline via **mock Jev** (fixture transport equivalent to CLI `--mock-jev`).
3. Aggregate label shown prominently.
4. Optional compact display of `keys_fired` / scores / reasons.
5. Correction suggestion shown **only** when label is `errado`|`revisao` **and** mock correction is enabled and the existing mock path returns a suggestion.
6. UI copy warns: synthetic text only — never upload real patient / PHI data.
7. Live APIs remain blocked (no HTTP to TypeSafe/OpenRouter from this UI).

## Functional Requirements

- **FR-001**: Accept text-only ReportInput fields; reject empty findings/impression with a clear error.
- **FR-002**: Invoke `run_pipeline` with `MockJevTransport` + injectable test-double `CalibrationConfig` (same pattern as CLI `--mock-jev`).
- **FR-003**: Allow selecting a mock Jev scenario (`certo` | `revisao` | `errado`) mapped to existing fixtures under `tests/fixtures/jev_responses/`.
- **FR-004**: Optional mock OpenRouter correction toggle (uses `MockCorrectionAdapter` only).
- **FR-005**: Never call live adapters; never require API keys for the UI path.
- **FR-006**: No file upload of clinical images or real PHI; text areas only.

## Success Criteria

- **SC-001**: From a clean Codespace (or local venv with optional `ui` deps), `streamlit run` starts the form on the documented port.
- **SC-002**: Submitting synthetic text with mock scenario `certo` shows label `certo`.
- **SC-003**: With mock correction on and scenario `errado`|`revisao`, a suggestion block appears when the mock adapter succeeds.
- **SC-004**: `pytest -q` still passes; at least one unit/smoke test covers the UI helper / mock pipeline path without requiring a browser.

## Out of scope

- Live API authorization / production thresholds
- Hapvida tables or invented API fields
- FastAPI `POST /v1/qa` (Feature 001 Polish T028 remains optional; Streamlit fulfills this web ask)
- Real patient data or PHI fixtures

## Constraints

- Spec Kit artifacts in English; UI labels may be pt-BR for the form.
- Synthetic examples only.
- Prefer Streamlit; do not invent new aggregation rules.

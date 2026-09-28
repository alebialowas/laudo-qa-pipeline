# Plan: 002-web-mock-ui

## Goal

Add a lean Streamlit form that calls the existing `run_pipeline` with mock Jev (+ optional mock OpenRouter correction). No live HTTP.

## Approach

1. Optional dependency group `ui = ["streamlit>=1.30"]` in `pyproject.toml`.
2. Module `src/laudo_qa/webapp.py`:
   - Pure helpers: resolve mock fixture paths, build CLI-equivalent `CalibrationConfig` test doubles, `run_mock_evaluation(...)` → serializable result dict.
   - Streamlit `main()`: form + results; import streamlit only inside UI entry (tests import helpers without Streamlit).
3. Mock scenario selectbox maps to existing `seven_answers_{certo,revisao,errado}.json`.
4. Correction checkbox wires `MockCorrectionAdapter` when enabled (same as CLI `--enable-correction --mock-openrouter`).
5. Docs: `docs/web-ui.md` + README snippet for Codespaces (`streamlit run …`, port 8501).
6. Smoke/unit test imports helpers and asserts labels for each mock scenario.

## Stack

- Streamlit (preferred for Codespaces form)
- Existing package: `pipeline`, `MockJevTransport`, `MockCorrectionAdapter`, `CalibrationConfig`

## Non-goals

- FastAPI surface (leave T028 unchecked unless separately shipped)
- Live OpenRouter/TypeSafe
- New domain fields

## Verification

- `pip install -e ".[dev,ui]"`
- `pytest -q`
- `streamlit run src/laudo_qa/webapp.py --server.port 8501`

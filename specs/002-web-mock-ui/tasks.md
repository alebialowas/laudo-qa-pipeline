# Tasks: 002-web-mock-ui

- [x] T001 Add optional `[project.optional-dependencies] ui = ["streamlit>=1.30"]` in `pyproject.toml`; document in README / `docs/web-ui.md`
- [x] T002 Implement `src/laudo_qa/webapp.py`: mock helpers + Streamlit form (findings/impression, optional modality/id, mock scenario, Avaliar (mock), label display, optional suggestion)
- [x] T003 Wire helpers to existing `run_pipeline` + `MockJevTransport` + optional `MockCorrectionAdapter` (no live HTTP)
- [x] T004 Unit/smoke test for mock evaluation helper (certo/revisao/errado); ensure full `pytest -q` passes
- [x] T005 Docs: Codespaces run note (`streamlit run`, port 8501); PHI warning in UI copy; note Feature 001 T028 (FastAPI) left unchecked — Streamlit fulfills web ask
- [x] T006 Commit + push; keep `001-laudo-text-qa` and `main` aligned

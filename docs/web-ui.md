# Web mock UI (Streamlit)

Feature `002-web-mock-ui`: browser form for synthetic pt-BR laudo text. Uses **mock Jev** (+ optional **mock OpenRouter** correction). Live APIs stay blocked.

## Install

```bash
pip install -e ".[dev,ui]"
```

## Run (local or Codespaces)

```bash
streamlit run src/laudo_qa/webapp.py --server.port 8501 --server.address 0.0.0.0
```

- Default Streamlit port: **8501** (forward in Codespaces / VS Code Ports panel).
- Open the forwarded URL; fill **findings** + **impression**; choose mock scenario; click **Avaliar (mock)**.

Equivalent CLI:

```bash
laudo-qa run --fixture tests/fixtures/reports/synthetic_ok.json --mock-jev
# with correction mock:
laudo-qa run --fixture tests/fixtures/reports/synthetic_errado.json --mock-jev \
  --mock-response tests/fixtures/jev_responses/seven_answers_errado.json \
  --enable-correction --mock-openrouter
```

## PHI / safety

- **Synthetic text only** — never paste real patient data.
- No image upload; text areas only.
- No `OPENROUTER_API_KEY` / TypeSafe key required for this UI.

## Note on FastAPI (Feature 001 T028)

Polish task **T028** (`POST /v1/qa`) remains optional and unchecked. This Streamlit form fulfills the web demo ask separately.

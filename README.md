# Laudo QA Pipeline

Text-only radiology report quality gate (`findings` + `impression`, `pt-BR`).

- **Jev (TypeSafe)** `jev-1.13.0` via `POST /v1/systemone` — quality questions
- **Code-side aggregation** → `certo` | `revisao` | `errado` (thresholds `TBD_calib`)
- **OpenRouter** correction suggest only on `errado`|`revisao` (US2 — mock path available)
- **Web mock UI** (Streamlit) — Feature `002-web-mock-ui`

## Constraints

- Text quality only — no image diagnosis, no PHI fixtures
- No live TypeSafe/OpenRouter API calls until explicitly authorized (mocks/fixtures)
- Thresholds remain `TBD_calib` placeholders — never invent production numbers


## Two-stage models

1. **Triage / quality gate:** TypeSafe **Jev** `jev-1.13.0` (Choice / Score / Noul) — labels `certo` | `revisao` | `errado`
2. **Correction suggest (only on `errado`|`revisao`):** OpenRouter **`openai/gpt-6-luna`** via `OPENROUTER_API_KEY` + `OPENROUTER_MODEL`

Live OpenRouter stays blocked until authorized; mock path works without keys. Override model per run with `--openrouter-model`.

## Quickstart

See [`specs/001-laudo-text-qa/quickstart.md`](specs/001-laudo-text-qa/quickstart.md).

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
laudo-qa run --fixture tests/fixtures/reports/synthetic_ok.json --mock-jev
```

## Web UI (mock)

See [`docs/web-ui.md`](docs/web-ui.md) and [`specs/002-web-mock-ui/`](specs/002-web-mock-ui/).

```bash
pip install -e ".[dev,ui]"
streamlit run src/laudo_qa/webapp.py --server.port 8501 --server.address 0.0.0.0
```

Forward port **8501** in Codespaces. Synthetic text only — never paste real PHI.

## Codespaces

Open: https://codespaces.new/alebialowas/laudo-qa-pipeline?ref=001-laudo-text-qa

### Secrets (API key + model)

In the GitHub UI: **Settings → Secrets and variables → Codespaces** (user or this private repo), create:

| Name | Purpose |
|---|---|
| `OPENROUTER_API_KEY` | OpenRouter API key (never commit) |
| `OPENROUTER_MODEL` | Model id, e.g. `openai/gpt-6-luna`, `openai/gpt-6-luna-pro` |
| `TYPESAFE_API_KEY` | Optional; only when live Jev is authorized |

Rebuild/reopen the Codespace after adding secrets so they appear as env vars.

Or locally / inside Codespace:

```bash
export OPENROUTER_API_KEY=sk-or-...
export OPENROUTER_MODEL=openai/gpt-6-luna
```

Choose model per run:

```bash
laudo-qa run --fixture tests/fixtures/reports/synthetic_ok.json --mock-jev \
  --enable-correction --mock-openrouter --openrouter-model openai/gpt-6-luna-pro
```

Default mock path (no keys):

```bash
pytest -q
laudo-qa run --fixture tests/fixtures/reports/synthetic_ok.json --mock-jev
```

Synthetic fixtures only — no real PHI.

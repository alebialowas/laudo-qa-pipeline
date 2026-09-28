# Laudo QA Pipeline

Text-only radiology report quality gate (`findings` + `impression`, `pt-BR`).

- **Jev (TypeSafe)** `jev-1.13.0` via `POST /v1/systemone` — quality questions
- **Code-side aggregation** → `certo` | `revisao` | `errado` (thresholds `TBD_calib`)
- **OpenRouter** correction suggest only on `errado`|`revisao` (US2 — not in MVP)

## Constraints

- Text quality only — no image diagnosis, no PHI fixtures
- No live TypeSafe/OpenRouter API calls until explicitly authorized (mocks/fixtures)
- Thresholds remain `TBD_calib` placeholders — never invent production numbers

## Quickstart

See [`specs/001-laudo-text-qa/quickstart.md`](specs/001-laudo-text-qa/quickstart.md).

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
laudo-qa run --fixture tests/fixtures/reports/synthetic_ok.json --mock-jev
```

## Codespaces

Open: https://codespaces.new/alebialowas/laudo-qa-pipeline?ref=001-laudo-text-qa

### Secrets (API key + model)

In the GitHub UI: **Settings → Secrets and variables → Codespaces** (user or this private repo), create:

| Name | Purpose |
|---|---|
| `OPENROUTER_API_KEY` | OpenRouter API key (never commit) |
| `OPENROUTER_MODEL` | Model id, e.g. `openai/gpt-4o-mini`, `anthropic/claude-3.5-sonnet` |
| `TYPESAFE_API_KEY` | Optional; only when live Jev is authorized |

Rebuild/reopen the Codespace after adding secrets so they appear as env vars.

Or locally / inside Codespace:

```bash
export OPENROUTER_API_KEY=sk-or-...
export OPENROUTER_MODEL=openai/gpt-4o-mini
```

Choose model per run:

```bash
laudo-qa run --fixture tests/fixtures/reports/synthetic_ok.json --mock-jev \
  --enable-correction --mock-openrouter --openrouter-model anthropic/claude-3.5-sonnet
```

Default mock path (no keys):

```bash
pytest -q
laudo-qa run --fixture tests/fixtures/reports/synthetic_ok.json --mock-jev
```

Synthetic fixtures only — no real PHI.


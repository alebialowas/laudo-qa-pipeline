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

Open this repo in GitHub Codespaces (devcontainer installs `.[dev]` on create):

```bash
pytest -q
laudo-qa run --fixture tests/fixtures/reports/synthetic_ok.json --mock-jev
```

Mocks only — no TypeSafe/OpenRouter keys needed for the MVP path. Synthetic fixtures only.

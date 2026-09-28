# Implementation Plan: Laudo Text QA Pipeline

**Branch**: `001-laudo-text-qa` | **Date**: 2026-09-28 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-laudo-text-qa/spec.md` (domain package v0 locked; clarify skipped — domain owner green)

**Note**: This plan designs a text-only radiology-report QA pipeline (pt-BR). Runtime code will live in this repository as a Python 3.11+ package (CLI-friendly; optional FastAPI surface). No Hapvida tables. Live OpenRouter calls (gate + correction) remain blocked until explicitly authorized — mocks/fixtures only (no API key required for mocks).

## Summary

Build a **text-only** quality gate for radiology report `findings` + `impression` (`language: "pt-BR"`): call **Jev via OpenRouter** with model pin **`typesafe/jev-1.13`** (same provider as correction; **no** TypeSafe `/v1/systemone` direct; **no** `TYPESAFE_API_KEY` for gate), seven domain questions (`Q_STRUCT` Choice, `Q_CONTRA`/`Q_LAT`/`Q_RESID`/`Q_AMB` Noul, `Q_GRAM` Score, `Q_ACTION` Choice), then **code-side** aggregate to `certo` | `revisao` | `errado`. On `errado`|`revisao`, optionally call an opaque OpenRouter correction adapter with model **`openai/gpt-6-luna`** (shared `OPENROUTER_API_KEY`) that suggests quote-cited fixes — never signs/releases clinically. Thresholds stay **`TBD_calib`** config placeholders (never production hardcodes). Fixtures are synthetic / de-identified only (US processing / ZDR — no real PHI).

**Plan reopen (2026-09-28)**: Alexandre decision — triage/gate = OpenRouter `typesafe/jev-1.13`; correction = `openai/gpt-6-luna`; auth only `OPENROUTER_API_KEY`. Existing MVP code may still mock the old TypeSafe client until a follow-up implement aligns runtime; Spec Kit artifacts here are source of truth for the reopen.

**Technical approach**: Python 3.11+ package with Pydantic models, httpx-based OpenRouter Jev gate client (opaque wire; application-facing question/answer semantics), pure-function aggregation engine with injectable `CalibrationConfig`, OpenRouter correction adapter protocol, pytest + fixture-driven unit/contract tests. Optional thin FastAPI `/v1/qa` for local demos; primary path is library + CLI.

## Technical Context

**Language/Version**: Python 3.11+

**Primary Dependencies**: Pydantic v2, httpx, pytest, pytest-asyncio (optional for parallel Jev), typer or argparse for CLI; FastAPI + Uvicorn optional for HTTP surface

**Storage**: N/A for v0 core gate — calibration logs as JSONL/files under gitignored `data/` (or stdout structured logs). No database. No Hapvida / Unity Catalog tables.

**Testing**: pytest; fixture-driven Jev response mocks; determinism tests for aggregation; no-PHI fixture audit; contract schema checks against `contracts/`

**Target Platform**: Linux / macOS developer workstation and CI; personal experiment under `alebialowas` (not a clinical device)

**Project Type**: Single Python package (library + CLI; optional FastAPI)

**Performance Goals**: Single-report gate with seven questions in one OpenRouter Jev call (parallel-by-API: all questions in one logical `questions` map); aggregation pure and sub-millisecond; correction OpenRouter call only when label ≠ `certo`

**Constraints**:
- Text only — no image clinical input; no diagnosis-from-images
- Jev gate via OpenRouter model `typesafe/jev-1.13`; opaque wire — do not invent OpenRouter JSON fields
- Correction via OpenRouter model `openai/gpt-6-luna`; shared env `OPENROUTER_API_KEY`; mocks without key
- `TBD_calib` thresholds never hardcoded for production
- Synthetic fixtures only (US processing / ZDR)
- Secrets out of git; no GitHub push until explicit publish phase
- Spec Kit artifacts English

**Scale/Scope**: One ReportInput → seven Jev keys → one AggregateLabel → optional CorrectionSuggestion → CalibrationLog; small PT labeled fixture set for calibration later

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Gate | Evidence in this plan |
|---|---|---|
| **I. Text Quality Only — Never Clinical Diagnosis from Images** | **PASS** | `ReportInput` text fields only; validation rejects image/diagnosis paths; fixtures synthetic; outputs are text-quality labels/suggestions |
| **II. Jev via OpenRouter Is the Quality Gate** | **PASS** | Model pin OpenRouter `typesafe/jev-1.13`; auth `OPENROUTER_API_KEY` only; Choice/Score/Noul app semantics; state = Achados+Impressão(+modality); contract `jev-openrouter-gate.md` |
| **III. Aggregation Labels Are Code-Side; Thresholds After Calibration** | **PASS** | Pure aggregation in app code; `CalibrationConfig` holds `TBD_calib` placeholders; production path refuses unset/uncalibrated hardcodes |
| **IV. OpenRouter Correction Branch — Suggest Only, Never Sign/Release** | **PASS** | Branch only on `errado`\|`revisao`; model `openai/gpt-6-luna`; quote-cited issues; no clinical signature; shared `OPENROUTER_API_KEY` |
| **V. Spec-Driven English Artifacts; Chat May Be Portuguese** | **PASS** | This plan/research/contracts/tasks English; domain v0 locked Input |
| **VI. Secrets and Repository Hygiene** | **PASS** | `.env` / keys gitignored; no remote create/push this phase; target private `alebialowas/laudo-qa-pipeline` recorded only |
| **VII. No Invented External Schemas** | **PASS** | OpenRouter wire opaque; app-facing Jev Q/A semantics retained; explicitly **no Hapvida tables** |

**Post-Phase-1 re-check**: Still **PASS**. Design artifacts preserve all gates; Complexity Tracking empty (no justified violations).

## Project Structure

### Documentation (this feature)

```text
specs/001-laudo-text-qa/
├── plan.md              # This file
├── research.md          # Phase 0
├── data-model.md        # Phase 1
├── quickstart.md        # Phase 1
├── contracts/           # Phase 1
│   ├── jev-openrouter-gate.md   # current gate (OpenRouter typesafe/jev-1.13)
│   ├── jev-systemone.md         # DEPRECATED stub → jev-openrouter-gate.md
│   ├── aggregation.md
│   └── openrouter-adapter.md    # correction openai/gpt-6-luna + shared key
├── feature.json
├── spec.md
└── tasks.md             # /speckit.tasks — NOT created by /speckit.plan
```

### Source Code (repository root)

```text
src/laudo_qa/
├── __init__.py
├── models.py              # ReportInput, JevQuestionResult views, AggregateResult, CorrectionSuggestion, CalibrationLog
├── config.py              # CalibrationConfig (TBD_calib placeholders), settings from env
├── jev/
│   ├── __init__.py
│   ├── client.py          # OpenRouter Jev gate client (model typesafe/jev-1.13; OPENROUTER_API_KEY)
│   ├── questions.py       # Seven question builders (Q_STRUCT … Q_ACTION)
│   └── state.py           # Achados + Impressão (+ modality) concatenation
├── aggregation.py         # Deterministic certo|revisao|errado rules
├── openrouter/
│   ├── __init__.py
│   └── adapter.py         # Opaque CorrectionAdapter (openai/gpt-6-luna) + shared OPENROUTER_API_KEY
├── pipeline.py            # Orchestrate validate → Jev → aggregate → optional correct → log
├── logging_calib.py       # Emit CalibrationLog records
└── cli.py                 # CLI entry (optional FastAPI in api.py)

src/laudo_qa/api.py        # Optional FastAPI POST /v1/qa (thin wrapper)

tests/
├── unit/
│   ├── test_aggregation.py
│   ├── test_state.py
│   └── test_no_phi_fixtures.py
├── contract/
│   ├── test_jev_request_schema.py
│   └── test_aggregation_contract.py
├── integration/
│   └── test_pipeline_mocked.py
└── fixtures/
    ├── reports/             # Synthetic pt-BR laudos only
    └── jev_responses/       # Recorded/mocked SystemOneResponse shapes

pyproject.toml
.env.example               # OPENROUTER_API_KEY (+ optional OPENROUTER_MODEL / OPENROUTER_JEV_MODEL) — no secrets; no TYPESAFE_API_KEY for gate
README.md
data/                      # gitignored calibration JSONL / runtime
```

**Structure Decision**: Single-project Python package under `src/laudo_qa/` with `tests/` at repo root — matches Spec Kit default and CLI/library dual use. FastAPI is optional and additive (`api.py`), not a separate frontend/backend split.

## Complexity Tracking

> No constitution violations requiring justification.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| — | — | — |

## Plan reopen note (2026-09-28)

Alexandre decision: Jev gate moves to OpenRouter `typesafe/jev-1.13`; correction stays `openai/gpt-6-luna`; single auth `OPENROUTER_API_KEY`. Spec/plan/contracts amended (constitution v1.1.0). **Runtime follow-up (not this docs commit):** retarget `src/laudo_qa/jev/client.py` and contract tests from TypeSafe `/v1/systemone` to OpenRouter gate; keep mocks keyless; live still blocked. Existing task IDs T011/T014 wording are historically TypeSafe — implement phase should treat `jev-openrouter-gate.md` as authoritative.

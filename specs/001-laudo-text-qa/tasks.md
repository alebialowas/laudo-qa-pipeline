> **Plan reopen 2026-09-28:** Gate transport is OpenRouter `typesafe/jev-1.13` + `OPENROUTER_API_KEY` (see `contracts/jev-openrouter-gate.md`). Historical task wording mentioning TypeSafe `/v1/systemone` / `TYPESAFE_API_KEY` / `jev-1.13.0` is superseded for **new** implement work; completed MVP mocks remain until a follow-up implement retargets the client. Live still blocked. Mocks must stay keyless.

---
description: "Task list for Laudo Text QA Pipeline implementation"
---

# Tasks: Laudo Text QA Pipeline

**Input**: Design documents from `/specs/001-laudo-text-qa/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md, `.specify/memory/constitution.md`

**Tests**: Lean suite required — aggregation determinism (SC-002), no-PHI fixtures (SC-005), Jev request contract, mocked pipeline, OpenRouter branch gating. No live TypeSafe/OpenRouter calls.

**Organization**: Setup → Foundational → US1 (Jev+aggregate) → US2 (OpenRouter) → US3 (calibration/fixtures) → Polish

**Locks**:
- Confidence-critical keys → `revisao`: `Q_CONTRA`, `Q_LAT`, `Q_RESID`, `Q_AMB`, `Q_GRAM`, `Q_ACTION`
- `Q_STRUCT` **excluded** from confidence-critical list (routes to `revisao` solely via `choice ≠ completo`)
- Thresholds = `TBD_calib` placeholders; never production hardcodes
- No Hapvida tables; synthetic fixtures only; no GitHub push

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete sibling tasks)
- **[Story]**: `[US1]`…`[US3]` for story phases only; Setup / Foundational / Polish have no story label
- Every task includes an exact file path

## Path Conventions

```text
src/laudo_qa/          # package
tests/unit|contract|integration|fixtures/
specs/001-laudo-text-qa/contracts/
.env.example
pyproject.toml
```

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Initialize Python package layout and tooling — no story logic yet.

- [x] T001 Create directory layout `src/laudo_qa/`, `src/laudo_qa/jev/`, `src/laudo_qa/openrouter/`, `tests/unit/`, `tests/contract/`, `tests/integration/`, `tests/fixtures/reports/`, `tests/fixtures/jev_responses/`, `data/` (gitignored) with package `__init__.py` markers under `src/laudo_qa/`
- [x] T002 [P] Initialize Python 3.11+ project in `./pyproject.toml` with package `laudo_qa`, deps Pydantic v2, httpx, typer (CLI), optional extras `api` (fastapi, uvicorn) and `dev` (pytest, pytest-asyncio, ruff)
- [x] T003 [P] Create `./.env.example` at repo root documenting OpenRouter secrets (historically also TYPESAFE; **reopen:** gate auth is `OPENROUTER_API_KEY` only) and `ALLOW_UNCALIBRATED=false` — no real secrets
- [x] T004 [P] Add minimal `./README.md` pointing to `specs/001-laudo-text-qa/quickstart.md` and stating text-only / no PHI / no live calls until authorized

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Shared models, config placeholders, validation — MUST complete before any user story.

**⚠️ CRITICAL**: No user story work until this phase is complete

- [x] T005 Implement `CalibrationConfig` in `src/laudo_qa/config.py` with nullable `limiar_noul`, `limiar_gram`, `confidence_floor`, `noul_uncertainty_halfwidth` (all default `None` / TBD_calib), `allow_uncalibrated: bool = False`, and `assert_ready_for_production()` that raises if thresholds unset and not allow_uncalibrated
- [x] T006 [P] Define Pydantic v2 models in `src/laudo_qa/models.py`: `ReportInput` (optional `id`, optional `modality`, required non-empty `findings`/`impression`, `language` must be `pt-BR`), `JevQuestionResult`, `AggregateResult` (`label` enum `certo|revisao|errado`, `keys_fired`, `scores`, `reasons`, `config_fingerprint`), `CorrectionSuggestion` (`issues[{key,quote,fix}]`, optional rewrites, `clinically_signed=False`, `clinically_released=False`, optional `adapter_error`), `CalibrationLog`
- [x] T007 [P] Implement input validation helpers in `src/laudo_qa/models.py` (or `src/laudo_qa/validate.py`): reject empty findings/impression; reject/ignore image or diagnosis-from-image fields; unsupported language ≠ `pt-BR`
- [x] T008 Implement Jev state builder in `src/laudo_qa/jev/state.py`: concatenate `Achados` + `Impressão` and append `Modalidade` only when modality present
- [x] T009 [P] Add `src/laudo_qa/jev/__init__.py` and `src/laudo_qa/openrouter/__init__.py` package markers with public re-exports stubs

**Checkpoint**: Foundation ready — models/config/state exist; user stories can begin

---

## Phase 3: User Story 1 - Jev quality gate and code-side aggregation (Priority: P1) 🎯 MVP

**Goal**: Submit synthetic pt-BR findings+impression; obtain seven Jev results (mocked) and deterministic aggregate `certo|revisao|errado` per domain v0 + critical-keys lock.

**Independent Test**: Mocked Jev fixtures + configurable TBD_calib doubles → aggregation unit tests match documented rules; no live TypeSafe calls.

### Tests for User Story 1

> Write these tests FIRST; ensure they FAIL before implementation.

- [x] T010 [P] [US1] Unit tests for aggregation determinism and rule matrix in `tests/unit/test_aggregation.py`: identical vectors+config → identical label/reasons/keys_fired; cover errado (noul≥limiar, gram≤limiar, action=corrigir), revisao (struct≠completo, action=revisar, low confidence on each critical key, noul mid-band uncertainty), certo happy path; assert `Q_STRUCT` low confidence + choice `completo` alone does **not** force revisao
- [x] T011 [P] [US1] Contract test that built SystemOne request matches `specs/001-laudo-text-qa/contracts/jev-systemone.md` (model `jev-1.13.0`, seven keys, types choice/noul/score only) in `tests/contract/test_jev_request_schema.py`
- [x] T012 [P] [US1] Add synthetic fixtures `tests/fixtures/reports/synthetic_ok.json` and mocked answers `tests/fixtures/jev_responses/seven_answers_certo.json` (+ at least one errado and one revisao vector) — synthetic pt-BR only

### Implementation for User Story 1

- [x] T013 [P] [US1] Implement seven question builders in `src/laudo_qa/jev/questions.py` (`Q_STRUCT` choice completo|parcial|ausente; Noul CONTRA/LAT/RESID/AMB; `Q_GRAM` score 5 criteria; `Q_ACTION` aceitar|revisar|corrigir) per contracts/jev-systemone.md
- [x] T014 [US1] Implement TypeSafe client in `src/laudo_qa/jev/client.py`: `POST /v1/systemone` with documented fields only; Bearer `TYPESAFE_API_KEY`; map answers to `JevQuestionResult` including `domain_gram = score + 1` for Q_GRAM; injectable transport for mocks; surface HTTP/timeout errors without inventing scores
- [x] T015 [US1] Implement pure aggregation in `src/laudo_qa/aggregation.py` per `specs/001-laudo-text-qa/contracts/aggregation.md`: errado predicates then revisao predicates then certo; confidence-critical set exactly `{Q_CONTRA,Q_LAT,Q_RESID,Q_AMB,Q_GRAM,Q_ACTION}`; Choice/Score use `confidence < confidence_floor`; Noul critical keys use `abs(noul-0.5) ≤ noul_uncertainty_halfwidth`; `Q_STRUCT` only via `≠completo`; stable-sorted `keys_fired`/`reasons`; refuse unset thresholds unless `allow_uncalibrated`
- [x] T016 [US1] Implement pipeline orchestrator (validate → state → Jev → aggregate; correction stub no-op) in `src/laudo_qa/pipeline.py` returning AggregateResult + raw scores; fail-closed on transport errors; schema-incomplete → revisao or error per research R3
- [x] T017 [US1] Add CLI entry `src/laudo_qa/cli.py` with `run --fixture … --mock-jev` path using fixtures (no live calls)
- [x] T018 [US1] Integration test mocked pipeline end-to-end in `tests/integration/test_pipeline_mocked.py` asserting seven keys present, label in enum, no invented answers

**Checkpoint**: US1 MVP — mocked Jev gate + deterministic aggregation with critical-keys lock

---

## Phase 4: User Story 2 - OpenRouter correction suggestion on errado|revisao (Priority: P2)

**Goal**: On `errado`|`revisao`, obtain quote-cited suggestion via opaque OpenRouter adapter; never on `certo`; never clinically sign/release.

**Independent Test**: Mocked adapter + fixture labeled errado/revisao → branch fires with quotes; certo → adapter not called.

### Tests for User Story 2

- [x] T019 [P] [US2] Unit/integration tests in `tests/integration/test_pipeline_mocked.py` (or `tests/unit/test_openrouter_branch.py`): adapter invoked only for errado|revisao; skipped for certo; `clinically_signed`/`clinically_released` always false; missing quote → adapter/prompt failure path

### Implementation for User Story 2

- [x] T020 [P] [US2] Define `CorrectionAdapter` Protocol and `CorrectionSuggestion` mapping helpers in `src/laudo_qa/openrouter/adapter.py` per `specs/001-laudo-text-qa/contracts/openrouter-adapter.md` (env `OPENROUTER_API_KEY`; opaque vendor payload — do not invent HTTP field names in public API)
- [x] T021 [US2] Implement prompt skeleton (system: PT laudo text editor; cite quotes; no invented findings/diagnosis; never sign/release) and mock adapter for tests in `src/laudo_qa/openrouter/adapter.py` / `tests/fixtures/`
- [x] T022 [US2] Wire correction branch into `src/laudo_qa/pipeline.py`: call adapter only when label ∈ {errado, revisao} and enabled; on adapter timeout/error keep aggregate label + keys_fired with `suggestion.adapter_error`; never set clinical signature flags

**Checkpoint**: US1 + US2 — gate + gated correction suggest

---

## Phase 5: User Story 3 - Calibration logging and PT labeled fixtures (Priority: P3)

**Goal**: Emit CalibrationLog records; keep fixtures PHI-free; keep production thresholds as TBD_calib placeholders.

**Independent Test**: Synthetic fixture run writes log with required keys; PHI audit passes; no hardcoded production limiar values.

### Tests for User Story 3

- [x] T023 [P] [US3] No-PHI fixture audit in `tests/unit/test_no_phi_fixtures.py`: scan `tests/fixtures/**` for forbidden real-PHI markers / paths; assert only synthetic content
- [x] T024 [P] [US3] Unit test that production config path has no numeric limiar defaults (all None/TBD_calib) in `tests/unit/test_calibration_config.py`; test doubles only inside tests

### Implementation for User Story 3

- [x] T025 [US3] Implement `CalibrationLog` emitter in `src/laudo_qa/logging_calib.py` writing `{label, scores, keys_fired, suggestion, model_ids}` (JSONL under `data/` or structured stdout)
- [x] T026 [US3] Expand synthetic PT labeled fixtures under `tests/fixtures/reports/` (certo/revisao/errado examples) and ensure pipeline writes CalibrationLog in `src/laudo_qa/pipeline.py`
- [x] T027 [US3] Document TBD_calib workflow note in `docs/calibration.md` (placeholders, PT labeled calibration gate, US processing / no real PHI)

**Checkpoint**: Logging + fixtures ready for later calibration; still no production hardcodes

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Docs, optional API, hygiene — no scope expansion into Hapvida or live APIs.

- [ ] T028 [P] Optional FastAPI thin surface `POST /v1/qa` in `src/laudo_qa/api.py` wrapping pipeline (mocked-friendly); exclude secrets from responses
  - **Note (2026-09-28):** left unchecked — Streamlit form in Feature `002-web-mock-ui` (`src/laudo_qa/webapp.py`) fulfills the web demo ask; FastAPI remains optional bonus
- [ ] T029 [P] Add ruff/pytest config in `pyproject.toml` and ensure `pytest -q` passes lean suite
- [ ] T030 Run `specs/001-laudo-text-qa/quickstart.md` validation scenarios V1–V5 and fix gaps without inventing schemas
- [ ] T031 [P] Verify `.gitignore` excludes `.env`, `data/`, secrets, and `fixtures/raw-phi/`; confirm no keys in git status before commit

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup — **BLOCKS** all stories
- **US1 (Phase 3)**: after Foundational — MVP
- **US2 (Phase 4)**: after Foundational; integrates with US1 pipeline
- **US3 (Phase 5)**: after Foundational; best after US1 logging hooks
- **Polish (Phase 6)**: after desired stories

### User Story Dependencies

- **US1 (P1)**: no dependency on US2/US3
- **US2 (P2)**: uses AggregateResult from US1; independently testable with mocked label
- **US3 (P3)**: uses pipeline outputs; fixture/logging independently testable

### Parallel Opportunities

- T002–T004 parallel after T001
- T006–T007–T009 parallel within Foundational
- T010–T012 parallel (US1 tests/fixtures)
- T013 parallel with early US1 tests
- T019 parallel with T020
- T023–T024 parallel
- T028–T029–T031 parallel in Polish

---

## Parallel Example: User Story 1

```bash
# Tests/fixtures in parallel:
Task: "T010 unit aggregation determinism in tests/unit/test_aggregation.py"
Task: "T011 contract Jev request in tests/contract/test_jev_request_schema.py"
Task: "T012 synthetic fixtures under tests/fixtures/"

# Then implement questions + client + aggregation:
Task: "T013 questions.py"
Task: "T014 client.py"
Task: "T015 aggregation.py (critical-keys lock)"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup
2. Phase 2 Foundational
3. Phase 3 US1 (tests → Jev mock → aggregation with critical-keys lock)
4. **STOP** — validate quickstart V1–V3

### Incremental Delivery

1. Setup + Foundational
2. US1 → mocked gate MVP
3. US2 → correction suggest on errado|revisao
4. US3 → calibration logs + PHI-safe fixtures
5. Polish → optional API + quickstart V1–V5

---

## FR coverage notes (for analyze later)

| FR | Tasks |
|---|---|
| FR-001–FR-003 | T006, T007, T012, T023, T026 |
| FR-004–FR-006 | T008, T013, T014, T011 |
| FR-007–FR-009 | T005, T015, T010, T024 |
| FR-010–FR-012 | T020–T022, T019 |
| FR-013 | T025–T026 |
| FR-014 | contracts + T014/T020 (no invented schemas; no Hapvida) |
| FR-015–FR-016 | docs/process (no push tasks) |

---

## Notes

- Do **not** create GitHub remote or push
- Do **not** implement in this Spec Kit tasks phase — tasks.md only
- Critical-keys lock must remain visible in T010 + T015
- Live API authorization is an explicit future gate, not a task here

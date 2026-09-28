# Feature Specification: Laudo Text QA Pipeline

**Feature Branch**: `001-laudo-text-qa`

**Created**: 2026-09-28

**Status**: Tasks

**Input**: User description: "Text-only radiology report QA (pt-BR). Domain package v0 locked from Laudo QA Pipeline bot. Entrada: { id?, modality?, findings, impression, language: \"pt-BR\" } — text only; no image; no real PHI in fixtures. Jev quality gate via OpenRouter model pin typesafe/jev-1.13 (no TypeSafe /v1/systemone direct; auth OPENROUTER_API_KEY only); seven parallel questions (Q_STRUCT Choice, Q_CONTRA/Q_LAT/Q_RESID/Q_AMB Noul, Q_GRAM Score 1–5, Q_ACTION Choice). Code-side aggregation to certo|revisao|errado with TBD_calib thresholds (no production hardcode). OpenRouter correction branch only on errado|revisao — suggest with cited quotes; never sign/release clinically. Acceptance: PT labeled fixtures, valid Jev schema, deterministic aggregation, logging {label, scores, keys_fired, suggestion, model_ids}. Target private repo alebialowas/laudo-qa-pipeline. Block: no real PHI fixtures."

## Clarifications

### Session 2026-09-28

- Domain package **v0** is locked from the Laudo QA Pipeline bot and is treated as Input for this specify phase. No additional clarify session was required to write this baseline; open items (numeric thresholds, OpenRouter field details) are captured as Assumptions / blockers rather than invented.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Jev quality gate and code-side aggregation (Priority: P1)

As an operator running the pipeline on a synthetic pt-BR laudo text, I submit findings + impression (optional id/modality) and receive seven Jev question results plus a deterministic aggregate label `certo` | `revisao` | `errado` computed in code — without inventing clinical diagnoses or requiring images.

**Why this priority**: This is the core quality gate; without Jev + aggregation there is no product.

**Independent Test**: With mocked Jev responses (or recorded fixtures) for all seven questions and configurable `TBD_calib` placeholders, run aggregation unit tests and confirm label selection matches the documented rules for representative score combinations. No live TypeSafe calls required for this test.

**Acceptance Scenarios**:

1. **Given** a valid `ReportInput` with non-empty `findings` and `impression` and `language: "pt-BR"`, **When** the Jev gate runs, **Then** the system builds Jev state by concatenating Achados + Impressão (and modality if present) and issues seven parallel questions via OpenRouter with model pin `typesafe/jev-1.13` (auth `OPENROUTER_API_KEY`; no TypeSafe-direct gate).
2. **Given** valid schema-conformant Jev results for Q_STRUCT, Q_CONTRA, Q_LAT, Q_RESID, Q_GRAM, Q_AMB, and Q_ACTION, **When** aggregation runs, **Then** the output label is exactly one of `certo` | `revisao` | `errado` per the domain v0 rules below — with thresholds referenced as `TBD_calib` (not hardcoded production numbers).
3. **Given** Q_CONTRA, Q_LAT, Q_RESID, or Q_AMB ≥ `limiar_noul` (TBD_calib) **OR** Q_GRAM ≤ `limiar_gram` (TBD_calib) **OR** Q_ACTION = `corrigir`, **When** aggregation runs, **Then** the label is `errado`.
4. **Given** no `errado` condition, but low confidence on any critical key **OR** Q_ACTION = `revisar` **OR** Q_STRUCT ≠ `completo`, **When** aggregation runs, **Then** the label is `revisao`.
5. **Given** none of the `errado` or `revisao` conditions, **When** aggregation runs, **Then** the label is `certo`.
6. **Given** input that includes an image blob or clinical-diagnosis request, **When** the pipeline validates input, **Then** it rejects or ignores image/diagnosis paths and operates on text fields only.

---

### User Story 2 - OpenRouter correction suggestion on errado|revisao (Priority: P2)

As an operator, when the aggregate label is `errado` or `revisao`, I receive an OpenRouter-backed suggestion that lists issues with cited quotes and optional rewritten findings/impression — without the system signing or releasing the report clinically, and without inventing findings or diagnoses.

**Why this priority**: Correction assist is valuable but secondary to a trustworthy gate; must not run on `certo`.

**Independent Test**: With a fixture labeled `errado` (or `revisao`) and a mocked OpenRouter adapter returning a structured suggestion, verify the branch fires only for those labels, includes `keys_fired`, cites quotes, and never sets a clinical signature/release flag. With label `certo`, verify OpenRouter is not called.

**Acceptance Scenarios**:

1. **Given** aggregate label `errado` or `revisao` and fired Jev keys + scores, **When** the correction branch runs, **Then** the system calls the OpenRouter adapter (env `OPENROUTER_API_KEY`) with system prompt = Portuguese laudo editor (fix inconsistency/grammar only; cite quotes; do not invent findings/diagnosis) and user payload = laudo text + fired keys + scores.
2. **Given** a successful OpenRouter response, **When** the suggestion is parsed, **Then** output matches `{ issues:[{key, quote, fix}], rewritten_findings?, rewritten_impression? }` (adapter maps undocumented fields conservatively — do not invent API fields without docs).
3. **Given** aggregate label `certo`, **When** the pipeline finishes, **Then** OpenRouter is not invoked.
4. **Given** any correction suggestion, **When** results are returned, **Then** the system NEVER marks the report as clinically signed or released.

---

### User Story 3 - Calibration logging and PT labeled fixtures (Priority: P3)

As an operator preparing calibration, I store structured logs and Portuguese labeled fixtures so thresholds can be set later (`TBD_calib`) without baking uncalibrated cutoffs into production.

**Why this priority**: Enables safe production thresholds later; not required for the first mocked gate demo.

**Independent Test**: Process a small set of synthetic PT fixtures; assert each run writes a calibration log with `{label, scores, keys_fired, suggestion, model_ids}`; assert fixtures contain no real PHI; assert no production code path embeds numeric limiar values.

**Acceptance Scenarios**:

1. **Given** a completed pipeline run (mocked or live-authorized later), **When** logging runs, **Then** a `CalibrationLog` entry records `{ label, scores, keys_fired, suggestion, model_ids }` (and enough ids to reproduce Jev/OpenRouter model pins).
2. **Given** the fixture set, **When** reviewed for PHI, **Then** every fixture is synthetic or de-identified — zero real PHI.
3. **Given** production configuration, **When** inspected, **Then** `limiar_noul` / `limiar_gram` / confidence floors are not hardcoded uncalibrated numbers; they remain `TBD_calib` until PT labeled calibration completes.

---

### Edge Cases

- Missing or empty `findings` or `impression` — reject or mark Q_STRUCT path as non-completo; do not call OpenRouter inventing content.
- Optional `id` / `modality` absent — allowed; Jev state omits modality when absent.
- Jev returns invalid / incomplete schema for one question — fail closed toward `revisao` or explicit error; do not silently treat as `certo`.
- Jev timeout or HTTP error — surface failure; do not invent scores; do not call OpenRouter on fabricated keys.
- OpenRouter timeout or HTTP error after `errado`/`revisao` — still return aggregate label + keys_fired; suggestion may be null/error; never sign/release.
- Concurrent parallel Jev questions — all seven must be attributable in the log; partial completion must not drop keys_fired for successful ones.
- Noul scores exactly at `TBD_calib` boundary — behavior deferred until calibration defines inclusive/exclusive rules; document once calibrated.
- Language not `pt-BR` — out of scope for v0; reject or flag unsupported.
- Residual template junk that does not conflict with conclusion — Q_RESID should not alone force `errado` unless Noul ≥ limiar (TBD_calib).
- Suggestion that invents new anatomy/diagnosis not in text — MUST be treated as adapter/prompt failure; constitution forbids inventing findings.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST accept `ReportInput` with optional `id`, optional `modality`, required `findings`, required `impression`, and `language: "pt-BR"`; text only — no image clinical input.
- **FR-002**: System MUST NOT perform clinical diagnosis from images and MUST NOT imply a signed clinical release.
- **FR-003**: Fixtures MUST be synthetic or de-identified only; real PHI in fixtures is forbidden.
- **FR-004**: Jev quality gate MUST use OpenRouter model pin `typesafe/jev-1.13` with auth `OPENROUTER_API_KEY` only (MUST NOT call TypeSafe `POST /v1/systemone` directly; MUST NOT require `TYPESAFE_API_KEY` for the gate); MUST NOT invent undocumented OpenRouter/TypeSafe wire fields.
- **FR-005**: Jev state MUST concatenate Achados (`findings`) + Impressão (`impression`), appending modality when present.
- **FR-006**: System MUST run these seven questions (parallel where feasible):
  1. **Q_STRUCT** (Choice) — usable findings+impression sections? `completo` | `parcial` | `ausente`
  2. **Q_CONTRA** (Noul) — contradiction findings vs impression?
  3. **Q_LAT** (Noul) — laterality conflict D/E/bilateral?
  4. **Q_RESID** (Noul) — residual template junk conflicting with conclusion?
  5. **Q_GRAM** (Score 1–5) — Portuguese quality (1 = severe sense-changing; 5 = clean)
  6. **Q_AMB** (Noul) — ambiguity blocking safe *text* clinical reading?
  7. **Q_ACTION** (Choice) — operacional `aceitar` | `revisar` | `corrigir`
- **FR-007**: Aggregation labels `certo` | `revisao` | `errado` MUST be computed in application code (not by Jev alone).
- **FR-008**: Aggregation MUST follow domain v0:
  - `errado` if Q_CONTRA/Q_LAT/Q_RESID/Q_AMB ≥ `limiar_noul` OR Q_GRAM ≤ `limiar_gram` OR Q_ACTION = `corrigir`
  - `revisao` if low confidence on any critical key OR Q_ACTION = `revisar` OR Q_STRUCT ≠ `completo`
  - else `certo`
- **FR-009**: Numeric thresholds (`limiar_noul`, `limiar_gram`, confidence floors) MUST remain `TBD_calib`; production MUST NOT hardcode uncalibrated values.
- **FR-010**: OpenRouter correction branch MUST run only when label is `errado` or `revisao`.
- **FR-011**: OpenRouter suggestions MUST cite quotes, MUST NOT invent findings/diagnoses, and MUST NEVER sign/release clinically.
- **FR-012**: Gate and correction MUST use OpenRouter adapters + environment variable `OPENROUTER_API_KEY` (correction default model `openai/gpt-6-luna`); mocks MUST work without a key; secrets MUST NOT be committed to git; live calls remain blocked until explicitly authorized.
- **FR-013**: Each run MUST be able to log `{ label, scores, keys_fired, suggestion, model_ids }` for calibration.
- **FR-014**: System MUST NOT invent Hapvida tables or TypeSafe/OpenRouter API fields without documented sources.
- **FR-015**: Target publish repository is private `alebialowas/laudo-qa-pipeline`; GitHub remote creation/push is out of scope for this specify phase.
- **FR-016**: Spec Kit artifacts for this feature MUST be English; operator chat MAY be Portuguese.

### Key Entities

- **ReportInput**: Text-only laudo payload — `id?`, `modality?`, `findings`, `impression`, `language` (`pt-BR`). No image; no real PHI in fixtures.
- **JevQuestionResult**: One of seven question outcomes (Choice / Score / Noul) with confidence/score fields as returned by documented Jev schema; includes question key (`Q_STRUCT` … `Q_ACTION`).
- **AggregateLabel**: Code-side enum `certo` | `revisao` | `errado` plus references to threshold placeholders (`TBD_calib`) and `keys_fired`.
- **CorrectionSuggestion**: Optional OpenRouter output — `issues[{key, quote, fix}]`, optional `rewritten_findings` / `rewritten_impression`; never a clinical signature.
- **CalibrationLog**: Persisted run record `{ label, scores, keys_fired, suggestion, model_ids }` for PT labeled calibration.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On PT labeled synthetic fixtures, Jev adapter (mocked or authorized) returns schema-valid results for all seven question keys in a single gate run.
- **SC-002**: Aggregation is deterministic: identical Jev result vectors + identical `TBD_calib` config always yield the same `AggregateLabel`.
- **SC-003**: OpenRouter is invoked in 0% of runs where label is `certo`, and only on `errado` | `revisao` when the correction branch is enabled.
- **SC-004**: 100% of correction suggestions that claim an issue include a non-empty `quote` drawn from the input text (or the run is marked adapter/prompt failure).
- **SC-005**: 100% of fixture files in the repo are synthetic/de-identified — audit finds zero real PHI.
- **SC-006**: Production config/code review finds zero hardcoded uncalibrated numeric limiar values (placeholders or calibrated values only after PT labeled calibration).
- **SC-007**: Every completed run can emit a log containing `{ label, scores, keys_fired, suggestion, model_ids }`.
- **SC-008**: Pipeline never sets a clinical signature/release flag (0 signature events in tests).

## Assumptions

- Domain package **v0** from the Laudo QA Pipeline bot is authoritative Input for questions, aggregation rules, and OpenRouter prompt skeleton.
- Numeric thresholds are unknown until PT labeled calibration (`TBD_calib`); tests use explicit test doubles, not production hardcodes.
- TypeSafe/Jev request and response field details follow `docs.typesafe.ai`; this specify phase does not invent fields.
- OpenRouter wire JSON has no local API doc in-repo yet; gate (`typesafe/jev-1.13`) and correction (`openai/gpt-6-luna`) adapters are opaque and env-keyed (`OPENROUTER_API_KEY`); field mapping will be documented in research when sources exist. Plan reopen 2026-09-28 superseded TypeSafe-direct gate.
- No Hapvida table schemas are in scope for v0.
- Live TypeSafe/OpenRouter calls are blocked during specify; implementation may mock until an explicit live-test authorization.
- Target GitHub repo `alebialowas/laudo-qa-pipeline` is private and not created in this phase.
- US processing / ZDR enterprise constraints reinforce the ban on real PHI fixtures.
- “Safe text clinical reading” in Q_AMB refers to ambiguity in the written report text, not imaging interpretation.

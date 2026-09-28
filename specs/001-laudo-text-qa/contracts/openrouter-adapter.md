# Contract: OpenRouter adapters (gate + correction)

**Feature**: 001-laudo-text-qa  
**Provider**: OpenRouter for **both** triage/gate and correction (two model ids, one auth).  
**Env**: `OPENROUTER_API_KEY` (shared); `OPENROUTER_MODEL` default `openai/gpt-6-luna` (correction); optional `OPENROUTER_JEV_MODEL` default `typesafe/jev-1.13` (gate — see `jev-openrouter-gate.md`); CLI `--openrouter-model` for correction override.  
**Rule**: No invented OpenRouter HTTP JSON fields in public contracts. Application Protocols + DTOs only; vendor wire format is adapter-private until documented in research.md.

## Two-stage models

| Stage | OpenRouter model id | Auth | Contract |
|---|---|---|---|
| Triage / quality gate | `typesafe/jev-1.13` | `OPENROUTER_API_KEY` | `jev-openrouter-gate.md` |
| Correction | `openai/gpt-6-luna` (default) | same key | this file |

`TYPESAFE_API_KEY` is **out of scope** for the gate path.

## When correction runs

| Aggregate label | Correction enabled | Adapter called? |
|---|---|---|
| `certo` | any | **No** |
| `errado` | true | Yes |
| `revisao` | true | Yes |
| `errado` / `revisao` | false | No |

## Protocol (Python sketch) — correction

```python
class CorrectionAdapter(Protocol):
    def suggest(
        self,
        report: ReportInput,
        *,
        label: Literal["errado", "revisao"],
        keys_fired: list[str],
        scores: dict,
    ) -> CorrectionSuggestion:
        """Return suggestion; on failure set adapter_error and empty issues — never raise clinical signature."""
        ...
```

Implementation MUST:

- Read API key from env `OPENROUTER_API_KEY` (not from git).
- Read correction model id from env `OPENROUTER_MODEL` or constructor/CLI override (default `openai/gpt-6-luna`).
- Use system prompt role: Portuguese laudo **text** editor — fix inconsistency/grammar only; cite quotes; do not invent findings/diagnoses; do not sign/release.
- Pass user payload: laudo text + `keys_fired` + `scores` + `label`.
- Map vendor response conservatively into `CorrectionSuggestion`.
- Always set `clinically_signed=false` and `clinically_released=false`.
- **Mocks MUST work without any API key.** Live remains blocked until explicit release.

## Application-level suggestion DTO

```json
{
  "issues": [
    {
      "key": "Q_CONTRA",
      "quote": "fragmento citado do laudo",
      "fix": "texto sugerido"
    }
  ],
  "rewritten_findings": null,
  "rewritten_impression": null,
  "clinically_signed": false,
  "clinically_released": false,
  "adapter_error": null
}
```

### Validation

- Every issue that claims a problem MUST include non-empty `quote` drawn from input text; otherwise mark that issue (or the whole suggestion) as adapter/prompt failure.
- MUST NOT invent anatomy/findings/diagnoses absent from input.
- On timeout/HTTP/parse error: return aggregate path intact with `suggestion.adapter_error` set; still never sign/release.

## Non-goals

- Documenting raw OpenRouter chat/completions field names here.
- Clinical authorization workflows.
- Hapvida-specific payloads.
- Reintroducing TypeSafe-direct gate auth.

# Contract: OpenRouter correction adapter (opaque)

**Feature**: 001-laudo-text-qa  
**Env**: `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` (default `openai/gpt-6-luna` (GPT-6 Luna; triage remains Jev); CLI `--openrouter-model`)  
**Rule**: No invented OpenRouter HTTP JSON fields. This contract defines the **application Protocol** and suggestion DTO only. Vendor wire format is adapter-private until a documented source is added to research.md.

## When it runs

| Aggregate label | Correction enabled | Adapter called? |
|---|---|---|
| `certo` | any | **No** |
| `errado` | true | Yes |
| `revisao` | true | Yes |
| `errado` / `revisao` | false | No |

## Protocol (Python sketch)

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
- Read model id from env `OPENROUTER_MODEL` or constructor/CLI override (Codespaces secret or containerEnv).
- Use system prompt role: Portuguese laudo **text** editor — fix inconsistency/grammar only; cite quotes; do not invent findings/diagnoses; do not sign/release.
- Pass user payload: laudo text + `keys_fired` + `scores` + `label`.
- Map vendor response conservatively into `CorrectionSuggestion`.
- Always set `clinically_signed=false` and `clinically_released=false`.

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

- Documenting raw OpenRouter chat/completions field names here (unknown / undocumented in-repo).
- Clinical authorization workflows.
- Hapvida-specific payloads.

# Contract: Jev quality gate via OpenRouter (`typesafe/jev-1.13`)

**Feature**: 001-laudo-text-qa  
**Decision (2026-09-28)**: Jev triage/gate does **not** call TypeSafe `POST /v1/systemone` directly. Gate runs through **OpenRouter** with model id **`typesafe/jev-1.13`**.  
**Auth**: `OPENROUTER_API_KEY` only (`TYPESAFE_API_KEY` is out of the gate path).  
**Rule**: Do **not** invent OpenRouter or TypeSafe wire fields. Application-facing question/answer semantics below stay domain-owned; vendor HTTP JSON is adapter-private until a documented source is cited in research.md.

## Transport

| Item | Value |
|---|---|
| Provider | OpenRouter (same provider as correction) |
| Gate model pin | `typesafe/jev-1.13` |
| Correction model (separate) | `openai/gpt-6-luna` (see `openrouter-adapter.md`) |
| Auth | `Authorization: Bearer ${OPENROUTER_API_KEY}` |
| Env | `OPENROUTER_API_KEY` (required for live); optional `OPENROUTER_JEV_MODEL` override (default `typesafe/jev-1.13`) |
| Live | **Blocked** until explicit release |
| Mocks | MUST work with **no** API key |

## Application-facing request semantics (unchanged domain pack)

The gate client builds one logical request with:

| Field | Type | Required | Usage |
|---|---|---|---|
| `state` | string | yes | Achados + Impressão (+ Modalidade when present) |
| `model` | string | yes | Logical pin logged as `typesafe/jev-1.13` (OpenRouter model id) |
| `questions` | map&lt;string, Question&gt; | yes | Keys: `Q_STRUCT`, `Q_CONTRA`, `Q_LAT`, `Q_RESID`, `Q_GRAM`, `Q_AMB`, `Q_ACTION` |

### Question primitives

| `type` | Extra fields | Feature keys |
|---|---|---|
| `noul` | `instructions`, optional `criteria.{true,false}` | `Q_CONTRA`, `Q_LAT`, `Q_RESID`, `Q_AMB` |
| `choice` | `instructions`, `criteria` map of option→rubric | `Q_STRUCT`, `Q_ACTION` |
| `score` | `instructions`, `criteria` ordered array (5 levels for Q_GRAM) | `Q_GRAM` |

### Sketch — logical gate payload (domain)

```json
{
  "state": "Achados:\n...\n\nImpressão:\n...",
  "model": "typesafe/jev-1.13",
  "questions": {
    "Q_STRUCT": {
      "type": "choice",
      "instructions": "As seções de achados e impressão estão utilizáveis e completas para leitura textual?",
      "criteria": {
        "completo": "Achados e impressão presentes e utilizáveis",
        "parcial": "Uma seção incompleta ou pouco utilizável",
        "ausente": "Seções ausentes ou não utilizáveis"
      }
    },
    "Q_CONTRA": { "type": "noul", "instructions": "Há contradição entre achados e impressão?" },
    "Q_LAT": { "type": "noul", "instructions": "Há conflito de lateralidade (D/E/bilateral) entre achados e impressão?" },
    "Q_RESID": { "type": "noul", "instructions": "Há texto residual de template em conflito com a conclusão?" },
    "Q_GRAM": {
      "type": "score",
      "instructions": "Qualidade do português do laudo (1=grave com mudança de sentido … 5=limpo)",
      "criteria": [
        "Grave: erros que mudam o sentido clínico do texto",
        "Ruim: muitos erros; sentido parcialmente comprometido",
        "Aceitável: erros presentes sem mudança grave de sentido",
        "Bom: poucos erros superficiais",
        "Limpo: português adequado e claro"
      ]
    },
    "Q_AMB": { "type": "noul", "instructions": "Há ambiguidade que impede leitura clínica segura do *texto* (não interpretação de imagem)?" },
    "Q_ACTION": {
      "type": "choice",
      "instructions": "Ação operacional recomendada sobre a qualidade textual",
      "criteria": {
        "aceitar": "Texto aceitável sem correção",
        "revisar": "Revisão humana recomendada",
        "corrigir": "Correção necessária"
      }
    }
  }
}
```

How this logical payload is wrapped for OpenRouter HTTP is **adapter-private** (chat/completions or vendor-specific) — do not invent field names in public contracts.

## Application-facing answer semantics

Map vendor responses into the same shapes used for aggregation:

| Shape | Fields |
|---|---|
| Noul | `{ "type": "noul", "noul": &lt;float&gt; }` — no confidence |
| Choice | `{ "type": "choice", "choice", "probabilities", "confidence" }` |
| Score | `{ "type": "score", "score", "legend", "probabilities", "confidence" }` |

Also capture resolved `model` id for `model_ids.jev` and optional usage tokens when present.

### Q_GRAM mapping

Score criteria remain 0…4 indices; domain Portuguese quality is **`domain_gram = score + 1`** (1–5) for aggregation vs `limiar_gram` (`TBD_calib`).

## Client obligations

- Live gate auth: `OPENROUTER_API_KEY` only — never `TYPESAFE_API_KEY` for this path.
- Pin OpenRouter model to `typesafe/jev-1.13` (or `OPENROUTER_JEV_MODEL` override).
- Map answers → `JevQuestionResult`; for `Q_GRAM` set `domain_gram = score + 1`.
- On HTTP/timeout/parse failure: surface error; do not invent answers; do not call correction on fabricated keys.
- **Mocks MUST run without any API key.**
- Live calls remain blocked until explicit release.

## Supersedes

This contract **supersedes** the former TypeSafe-direct `POST /v1/systemone` + `TYPESAFE_API_KEY` + model pin `jev-1.13.0` path. The file `jev-systemone.md` is retained only as a historical redirect stub.

## Non-goals

- Inventing OpenRouter wire JSON for the Jev model.
- Hapvida payload fields.
- Using `TYPESAFE_API_KEY` for the quality gate.

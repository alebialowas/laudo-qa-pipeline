# Contract: TypeSafe Jev `POST /v1/systemone`

**Feature**: 001-laudo-text-qa  
**Source**: [docs.typesafe.ai API](https://docs.typesafe.ai/api) / [jevwiki HTTP API](https://jevwiki.ai/wiki/reference/http-api.md)  
**Model pin**: `jev-1.13.0`  
**Rule**: Do **not** invent fields beyond this documented sketch.

## Endpoint

```http
POST https://api.typesafe.ai/v1/systemone
Authorization: Bearer ${TYPESAFE_API_KEY}
Content-Type: application/json
```

## Request (`SystemOneRequest`) — documented fields only

| Field | Type | Required | Usage in this feature |
|---|---|---|---|
| `state` | string \| object \| array | yes | String: Achados + Impressão (+ Modalidade when present) |
| `model` | string | yes | Always `"jev-1.13.0"` for this feature |
| `questions` | map&lt;string, Question&gt; | yes | Keys: `Q_STRUCT`, `Q_CONTRA`, `Q_LAT`, `Q_RESID`, `Q_GRAM`, `Q_AMB`, `Q_ACTION` |

### Question primitives

| `type` | Extra fields | Feature keys |
|---|---|---|
| `noul` | `instructions`, optional `criteria.{true,false}` | `Q_CONTRA`, `Q_LAT`, `Q_RESID`, `Q_AMB` |
| `choice` | `instructions`, `criteria` map of option→rubric | `Q_STRUCT`, `Q_ACTION` |
| `score` | `instructions`, `criteria` ordered array (5 levels for Q_GRAM) | `Q_GRAM` |

### Sketch — single gate request

```json
{
  "state": "Achados:\n...\n\nImpressão:\n...",
  "model": "jev-1.13.0",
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
    "Q_CONTRA": {
      "type": "noul",
      "instructions": "Há contradição entre achados e impressão?"
    },
    "Q_LAT": {
      "type": "noul",
      "instructions": "Há conflito de lateralidade (D/E/bilateral) entre achados e impressão?"
    },
    "Q_RESID": {
      "type": "noul",
      "instructions": "Há texto residual de template em conflito com a conclusão?"
    },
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
    "Q_AMB": {
      "type": "noul",
      "instructions": "Há ambiguidade que impede leitura clínica segura do *texto* (não interpretação de imagem)?"
    },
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

Instructions text above is domain-v0 intent sketch for implementers; final Portuguese rubrics may be tuned without changing keys/types.

## Response (`SystemOneResponse`) — documented fields only

| Field | Type | Required |
|---|---|---|
| `model` | string | yes — log resolved id (may be `jev-1.13.0`) |
| `answers` | map&lt;string, Answer&gt; | yes — keyed by question ids |
| `usage` | `{ input_tokens, output_tokens }` | yes |

### Answer shapes

**Noul** (no confidence):

```json
{ "type": "noul", "noul": 0.0 }
```

**Choice**:

```json
{
  "type": "choice",
  "choice": "completo",
  "probabilities": { "completo": 0.9, "parcial": 0.1, "ausente": 0.0 },
  "confidence": 0.85
}
```

**Score**:

```json
{
  "type": "score",
  "score": 3.2,
  "legend": { "0": "...", "1": "...", "2": "...", "3": "...", "4": "..." },
  "probabilities": { "0": 0.0, "1": 0.1, "2": 0.2, "3": 0.5, "4": 0.2 },
  "confidence": 0.7
}
```

## Client obligations

- Env: `TYPESAFE_API_KEY` (never commit).
- Pin `model` to `jev-1.13.0`.
- Map answers → `JevQuestionResult`; for `Q_GRAM` set `domain_gram = score + 1`.
- On HTTP/timeout: surface failure; do not invent answers; do not call OpenRouter on fabricated keys.
- Live calls blocked in specify/plan/tasks; tests use fixtures matching this schema.

## Non-goals

- No undocumented TypeSafe fields.
- No Hapvida payload fields.

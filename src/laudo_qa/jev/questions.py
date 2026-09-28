"""Seven question builders for Jev SystemOne (domain v0 keys/types)."""

from __future__ import annotations

from typing import Any

QUESTION_KEYS = (
    "Q_STRUCT",
    "Q_CONTRA",
    "Q_LAT",
    "Q_RESID",
    "Q_GRAM",
    "Q_AMB",
    "Q_ACTION",
)

JEV_MODEL = "jev-1.13.0"


def build_questions() -> dict[str, dict[str, Any]]:
    """Return the seven documented questions (choice / noul / score only)."""
    return {
        "Q_STRUCT": {
            "type": "choice",
            "instructions": (
                "As seções de achados e impressão estão utilizáveis e completas "
                "para leitura textual?"
            ),
            "criteria": {
                "completo": "Achados e impressão presentes e utilizáveis",
                "parcial": "Uma seção incompleta ou pouco utilizável",
                "ausente": "Seções ausentes ou não utilizáveis",
            },
        },
        "Q_CONTRA": {
            "type": "noul",
            "instructions": "Há contradição entre achados e impressão?",
        },
        "Q_LAT": {
            "type": "noul",
            "instructions": (
                "Há conflito de lateralidade (D/E/bilateral) entre achados e impressão?"
            ),
        },
        "Q_RESID": {
            "type": "noul",
            "instructions": "Há texto residual de template em conflito com a conclusão?",
        },
        "Q_GRAM": {
            "type": "score",
            "instructions": (
                "Qualidade do português do laudo (1=grave com mudança de sentido … 5=limpo)"
            ),
            "criteria": [
                "Grave: erros que mudam o sentido clínico do texto",
                "Ruim: muitos erros; sentido parcialmente comprometido",
                "Aceitável: erros presentes sem mudança grave de sentido",
                "Bom: poucos erros superficiais",
                "Limpo: português adequado e claro",
            ],
        },
        "Q_AMB": {
            "type": "noul",
            "instructions": (
                "Há ambiguidade que impede leitura clínica segura do *texto* "
                "(não interpretação de imagem)?"
            ),
        },
        "Q_ACTION": {
            "type": "choice",
            "instructions": "Ação operacional recomendada sobre a qualidade textual",
            "criteria": {
                "aceitar": "Texto aceitável sem correção",
                "revisar": "Revisão humana recomendada",
                "corrigir": "Correção necessária",
            },
        },
    }


def build_systemone_request(state: str) -> dict[str, Any]:
    """Full SystemOneRequest: model pin + seven questions."""
    return {
        "state": state,
        "model": JEV_MODEL,
        "questions": build_questions(),
    }

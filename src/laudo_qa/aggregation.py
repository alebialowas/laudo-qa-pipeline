"""Pure deterministic aggregation: certo | revisao | errado."""

from __future__ import annotations

from typing import Any, Iterable

from laudo_qa.config import CalibrationConfig
from laudo_qa.models import (
    AggregateLabel,
    AggregateResult,
    AnswerType,
    JevQuestionResult,
    QuestionKey,
)

# Confidence-critical set — Q_STRUCT EXCLUDED (revisao solely via choice != completo)
CONFIDENCE_CRITICAL_KEYS: frozenset[str] = frozenset(
    {
        QuestionKey.Q_CONTRA.value,
        QuestionKey.Q_LAT.value,
        QuestionKey.Q_RESID.value,
        QuestionKey.Q_AMB.value,
        QuestionKey.Q_GRAM.value,
        QuestionKey.Q_ACTION.value,
    }
)

NOUL_ERRADO_KEYS = (
    QuestionKey.Q_CONTRA.value,
    QuestionKey.Q_LAT.value,
    QuestionKey.Q_RESID.value,
    QuestionKey.Q_AMB.value,
)


def _by_key(results: Iterable[JevQuestionResult]) -> dict[str, JevQuestionResult]:
    return {r.key.value: r for r in results}


def _score_view(r: JevQuestionResult) -> dict[str, Any]:
    view: dict[str, Any] = {"type": r.type.value}
    if r.choice is not None:
        view["choice"] = r.choice
    if r.noul is not None:
        view["noul"] = r.noul
    if r.score is not None:
        view["score"] = r.score
    if r.domain_gram is not None:
        view["domain_gram"] = r.domain_gram
    if r.confidence is not None:
        view["confidence"] = r.confidence
    if r.schema_incomplete:
        view["schema_incomplete"] = True
    return view


def aggregate(
    results: list[JevQuestionResult],
    config: CalibrationConfig,
    *,
    fail_soft_schema: bool = True,
) -> AggregateResult:
    """
    Evaluate errado predicates, then revisao, else certo.

    Refuses unset thresholds unless allow_uncalibrated.
    Schema-incomplete keys → revisao (fail-soft) when at least one valid answer exists.
    """
    config.assert_ready_for_production()

    by_key = _by_key(results)
    scores = {k: _score_view(v) for k, v in sorted(by_key.items())}

    errado_keys: list[str] = []
    errado_reasons: list[str] = []
    revisao_keys: list[str] = []
    revisao_reasons: list[str] = []

    incomplete = [k for k, r in by_key.items() if r.schema_incomplete]
    valid_count = sum(1 for r in by_key.values() if not r.schema_incomplete)

    if incomplete:
        if valid_count == 0:
            raise ValueError(
                f"schema_incomplete for all keys: {sorted(incomplete)}; refuse certo"
            )
        if fail_soft_schema:
            for k in sorted(incomplete):
                revisao_keys.append(k)
                revisao_reasons.append(f"schema_incomplete:{k}")
        else:
            raise ValueError(f"schema_incomplete:{sorted(incomplete)}")

    # --- errado predicates ---
    limiar_noul = config.limiar_noul
    limiar_gram = config.limiar_gram

    if limiar_noul is not None:
        for key in NOUL_ERRADO_KEYS:
            r = by_key.get(key)
            if r is None or r.schema_incomplete or r.noul is None:
                continue
            if r.noul >= limiar_noul:
                errado_keys.append(key)
                errado_reasons.append(f"noul_ge_limiar:{key}")

    gram = by_key.get(QuestionKey.Q_GRAM.value)
    if (
        limiar_gram is not None
        and gram is not None
        and not gram.schema_incomplete
        and gram.domain_gram is not None
        and gram.domain_gram <= limiar_gram
    ):
        errado_keys.append(QuestionKey.Q_GRAM.value)
        errado_reasons.append("gram_le_limiar")

    action = by_key.get(QuestionKey.Q_ACTION.value)
    if (
        action is not None
        and not action.schema_incomplete
        and action.choice == "corrigir"
    ):
        errado_keys.append(QuestionKey.Q_ACTION.value)
        errado_reasons.append("action_corrigir")

    if errado_keys:
        return AggregateResult(
            label=AggregateLabel.ERRADO,
            keys_fired=sorted(set(errado_keys)),
            scores=scores,
            reasons=sorted(set(errado_reasons)),
            config_fingerprint=config.fingerprint(),
        )

    # --- revisao predicates ---
    confidence_floor = config.confidence_floor
    halfwidth = config.noul_uncertainty_halfwidth

    for key in sorted(CONFIDENCE_CRITICAL_KEYS):
        r = by_key.get(key)
        if r is None or r.schema_incomplete:
            continue
        if r.type in (AnswerType.CHOICE, AnswerType.SCORE):
            if (
                confidence_floor is not None
                and r.confidence is not None
                and r.confidence < confidence_floor
            ):
                revisao_keys.append(key)
                revisao_reasons.append(f"low_confidence:{key}")
        elif r.type == AnswerType.NOUL:
            if (
                halfwidth is not None
                and r.noul is not None
                and abs(r.noul - 0.5) <= halfwidth
            ):
                revisao_keys.append(key)
                revisao_reasons.append(f"noul_uncertain:{key}")

    if (
        action is not None
        and not action.schema_incomplete
        and action.choice == "revisar"
    ):
        revisao_keys.append(QuestionKey.Q_ACTION.value)
        revisao_reasons.append("action_revisar")

    struct = by_key.get(QuestionKey.Q_STRUCT.value)
    if (
        struct is not None
        and not struct.schema_incomplete
        and struct.choice is not None
        and struct.choice != "completo"
    ):
        revisao_keys.append(QuestionKey.Q_STRUCT.value)
        revisao_reasons.append("struct_ne_completo")

    if revisao_keys:
        return AggregateResult(
            label=AggregateLabel.REVISAO,
            keys_fired=sorted(set(revisao_keys)),
            scores=scores,
            reasons=sorted(set(revisao_reasons)),
            config_fingerprint=config.fingerprint(),
        )

    return AggregateResult(
        label=AggregateLabel.CERTO,
        keys_fired=[],
        scores=scores,
        reasons=[],
        config_fingerprint=config.fingerprint(),
    )

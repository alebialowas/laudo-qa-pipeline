"""Aggregation determinism and rule matrix (SC-002 / critical-keys lock)."""

from __future__ import annotations

import copy

import pytest

from laudo_qa.aggregation import CONFIDENCE_CRITICAL_KEYS, aggregate
from laudo_qa.config import CalibrationConfig
from laudo_qa.models import AggregateLabel, AnswerType, JevQuestionResult, QuestionKey
from helpers import load_jev_results


def _result(
    key: str,
    *,
    type_: str = "noul",
    choice: str | None = None,
    noul: float | None = None,
    score: float | None = None,
    domain_gram: float | None = None,
    confidence: float | None = None,
    incomplete: bool = False,
) -> JevQuestionResult:
    return JevQuestionResult(
        key=QuestionKey(key),
        type=AnswerType(type_),
        choice=choice,
        noul=noul,
        score=score,
        domain_gram=domain_gram,
        confidence=confidence,
        raw={},
        schema_incomplete=incomplete,
    )


def _happy_vector() -> list[JevQuestionResult]:
    return [
        _result("Q_STRUCT", type_="choice", choice="completo", confidence=0.9),
        _result("Q_CONTRA", noul=0.08),
        _result("Q_LAT", noul=0.05),
        _result("Q_RESID", noul=0.04),
        _result("Q_GRAM", type_="score", score=3.5, domain_gram=4.5, confidence=0.85),
        _result("Q_AMB", noul=0.1),
        _result("Q_ACTION", type_="choice", choice="aceitar", confidence=0.8),
    ]


def test_critical_keys_lock_excludes_q_struct():
    assert "Q_STRUCT" not in CONFIDENCE_CRITICAL_KEYS
    assert CONFIDENCE_CRITICAL_KEYS == {
        "Q_CONTRA",
        "Q_LAT",
        "Q_RESID",
        "Q_AMB",
        "Q_GRAM",
        "Q_ACTION",
    }


def test_determinism_identical_vectors(test_calib: CalibrationConfig):
    v = _happy_vector()
    a = aggregate(v, test_calib)
    b = aggregate(copy.deepcopy(v), test_calib)
    assert a.label == b.label == AggregateLabel.CERTO
    assert a.keys_fired == b.keys_fired
    assert a.reasons == b.reasons
    assert a.config_fingerprint == b.config_fingerprint


def test_certo_happy_path(test_calib: CalibrationConfig):
    r = aggregate(_happy_vector(), test_calib)
    assert r.label == AggregateLabel.CERTO
    assert r.keys_fired == []
    assert r.reasons == []


def test_errado_noul_ge_limiar(test_calib: CalibrationConfig):
    v = _happy_vector()
    v[1] = _result("Q_CONTRA", noul=0.85)  # >= 0.7
    r = aggregate(v, test_calib)
    assert r.label == AggregateLabel.ERRADO
    assert "Q_CONTRA" in r.keys_fired
    assert "noul_ge_limiar:Q_CONTRA" in r.reasons


def test_errado_gram_le_limiar(test_calib: CalibrationConfig):
    v = _happy_vector()
    # domain_gram = 1.5 <= limiar_gram 2.0
    v[4] = _result("Q_GRAM", type_="score", score=0.5, domain_gram=1.5, confidence=0.8)
    r = aggregate(v, test_calib)
    assert r.label == AggregateLabel.ERRADO
    assert "Q_GRAM" in r.keys_fired
    assert "gram_le_limiar" in r.reasons


def test_errado_action_corrigir(test_calib: CalibrationConfig):
    v = _happy_vector()
    v[6] = _result("Q_ACTION", type_="choice", choice="corrigir", confidence=0.9)
    r = aggregate(v, test_calib)
    assert r.label == AggregateLabel.ERRADO
    assert "action_corrigir" in r.reasons


def test_revisao_struct_ne_completo(test_calib: CalibrationConfig):
    v = _happy_vector()
    v[0] = _result("Q_STRUCT", type_="choice", choice="parcial", confidence=0.9)
    r = aggregate(v, test_calib)
    assert r.label == AggregateLabel.REVISAO
    assert "Q_STRUCT" in r.keys_fired
    assert "struct_ne_completo" in r.reasons


def test_revisao_action_revisar(test_calib: CalibrationConfig):
    v = _happy_vector()
    v[6] = _result("Q_ACTION", type_="choice", choice="revisar", confidence=0.9)
    r = aggregate(v, test_calib)
    assert r.label == AggregateLabel.REVISAO
    assert "action_revisar" in r.reasons


def test_revisao_low_confidence_critical_gram(test_calib: CalibrationConfig):
    v = _happy_vector()
    v[4] = _result("Q_GRAM", type_="score", score=3.0, domain_gram=4.0, confidence=0.3)
    r = aggregate(v, test_calib)
    assert r.label == AggregateLabel.REVISAO
    assert "low_confidence:Q_GRAM" in r.reasons


@pytest.mark.parametrize("key", ["Q_ACTION"])
def test_revisao_low_confidence_critical_action(test_calib: CalibrationConfig, key: str):
    v = _happy_vector()
    v[6] = _result(key, type_="choice", choice="aceitar", confidence=0.2)
    r = aggregate(v, test_calib)
    assert r.label == AggregateLabel.REVISAO
    assert f"low_confidence:{key}" in r.reasons


def test_revisao_noul_uncertain_midband(test_calib: CalibrationConfig):
    v = _happy_vector()
    # |0.5 - 0.5| = 0 <= 0.1 halfwidth
    v[1] = _result("Q_CONTRA", noul=0.5)
    r = aggregate(v, test_calib)
    assert r.label == AggregateLabel.REVISAO
    assert "noul_uncertain:Q_CONTRA" in r.reasons


def test_q_struct_low_confidence_completo_alone_not_revisao(test_calib: CalibrationConfig):
    """Q_STRUCT excluded from confidence-critical: low conf + completo → still certo."""
    v = _happy_vector()
    v[0] = _result("Q_STRUCT", type_="choice", choice="completo", confidence=0.1)
    r = aggregate(v, test_calib)
    assert r.label == AggregateLabel.CERTO
    assert "low_confidence:Q_STRUCT" not in r.reasons


def test_refuse_unset_thresholds():
    cfg = CalibrationConfig()  # all None, allow_uncalibrated=False
    with pytest.raises(ValueError, match="TBD_calib"):
        aggregate(_happy_vector(), cfg)


def test_allow_uncalibrated_permits_null_thresholds():
    cfg = CalibrationConfig(allow_uncalibrated=True)
    r = aggregate(_happy_vector(), cfg)
    assert r.label == AggregateLabel.CERTO


def test_fixture_certo_vector(test_calib: CalibrationConfig):
    results = load_jev_results("seven_answers_certo.json")
    # domain_gram mapped: score 3.5 → 4.5
    gram = next(x for x in results if x.key.value == "Q_GRAM")
    assert gram.domain_gram == pytest.approx(4.5)
    r = aggregate(results, test_calib)
    assert r.label == AggregateLabel.CERTO


def test_fixture_errado_vector(test_calib: CalibrationConfig):
    results = load_jev_results("seven_answers_errado.json")
    r = aggregate(results, test_calib)
    assert r.label == AggregateLabel.ERRADO
    assert "noul_ge_limiar:Q_CONTRA" in r.reasons


def test_fixture_revisao_vector(test_calib: CalibrationConfig):
    results = load_jev_results("seven_answers_revisao.json")
    r = aggregate(results, test_calib)
    assert r.label == AggregateLabel.REVISAO
    assert "struct_ne_completo" in r.reasons


def test_keys_fired_and_reasons_stable_sorted(test_calib: CalibrationConfig):
    v = _happy_vector()
    v[1] = _result("Q_CONTRA", noul=0.9)
    v[2] = _result("Q_LAT", noul=0.9)
    r = aggregate(v, test_calib)
    assert r.keys_fired == sorted(r.keys_fired)
    assert r.reasons == sorted(r.reasons)

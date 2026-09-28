"""Contract: SystemOne request matches jev-systemone.md."""

from __future__ import annotations

from laudo_qa.jev.client import JevClient, MockJevTransport
from laudo_qa.jev.questions import JEV_MODEL, QUESTION_KEYS, build_questions, build_systemone_request
from laudo_qa.jev.state import build_state
from laudo_qa.models import ReportInput


def test_model_pin_and_seven_keys(synthetic_ok: ReportInput):
    req = build_systemone_request(build_state(synthetic_ok))
    assert req["model"] == JEV_MODEL == "jev-1.13.0"
    assert set(req["questions"].keys()) == set(QUESTION_KEYS)
    assert len(req["questions"]) == 7


def test_question_types_only_choice_noul_score():
    qs = build_questions()
    expected = {
        "Q_STRUCT": "choice",
        "Q_CONTRA": "noul",
        "Q_LAT": "noul",
        "Q_RESID": "noul",
        "Q_GRAM": "score",
        "Q_AMB": "noul",
        "Q_ACTION": "choice",
    }
    for key, t in expected.items():
        assert qs[key]["type"] == t
        assert set(qs[key].keys()) <= {"type", "instructions", "criteria"}


def test_q_struct_and_action_criteria():
    qs = build_questions()
    assert set(qs["Q_STRUCT"]["criteria"].keys()) == {"completo", "parcial", "ausente"}
    assert set(qs["Q_ACTION"]["criteria"].keys()) == {"aceitar", "revisar", "corrigir"}


def test_q_gram_five_score_criteria():
    qs = build_questions()
    assert isinstance(qs["Q_GRAM"]["criteria"], list)
    assert len(qs["Q_GRAM"]["criteria"]) == 5


def test_state_concatenation(synthetic_ok: ReportInput):
    state = build_state(synthetic_ok)
    assert "Achados:" in state
    assert "Impressão:" in state
    assert "Modalidade:" in state
    assert synthetic_ok.findings.strip() in state
    assert synthetic_ok.impression.strip() in state
    assert synthetic_ok.modality and synthetic_ok.modality in state


def test_state_omits_modality_when_absent():
    r = ReportInput(
        findings="Achado sintetico A.",
        impression="Impressao sintetica B.",
        language="pt-BR",
    )
    state = build_state(r)
    assert "Modalidade:" not in state


def test_client_builds_matching_request(synthetic_ok: ReportInput):
    # transport unused for build_request
    client = JevClient(MockJevTransport(response={"model": JEV_MODEL, "answers": {}, "usage": {}}))
    req = client.build_request(synthetic_ok)
    assert req["model"] == "jev-1.13.0"
    assert set(req["questions"]) == set(QUESTION_KEYS)

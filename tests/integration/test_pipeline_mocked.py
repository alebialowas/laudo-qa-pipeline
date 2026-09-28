"""End-to-end mocked pipeline (US1+US2) — no live TypeSafe/OpenRouter."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from laudo_qa.config import CalibrationConfig
from laudo_qa.jev.client import JevClient, MockJevTransport, map_answer
from laudo_qa.jev.questions import QUESTION_KEYS
from laudo_qa.models import AggregateLabel, ReportInput
from laudo_qa.openrouter.adapter import MockCorrectionAdapter
from laudo_qa.pipeline import PipelineError, run_pipeline

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


@pytest.fixture
def calib() -> CalibrationConfig:
    return CalibrationConfig(
        limiar_noul=0.7,
        limiar_gram=2.0,
        confidence_floor=0.5,
        noul_uncertainty_halfwidth=0.1,
    )


def _run(name: str, report: ReportInput, calib: CalibrationConfig):
    path = FIXTURES / "jev_responses" / name
    client = JevClient(MockJevTransport(path=path))
    return run_pipeline(report, client, calib)


def test_pipeline_certo(synthetic_ok: ReportInput, calib: CalibrationConfig):
    result = _run("seven_answers_certo.json", synthetic_ok, calib)
    assert result.aggregate.label == AggregateLabel.CERTO
    assert len(result.results) == 7
    keys = {r.key.value for r in result.results}
    assert keys == set(QUESTION_KEYS)
    assert result.suggestion is None  # US1 correction stub
    assert result.model_ids["jev"] == "jev-1.13.0"
    # domain_gram mapping
    gram = next(r for r in result.results if r.key.value == "Q_GRAM")
    assert gram.score == 3.5
    assert gram.domain_gram == pytest.approx(4.5)


def test_pipeline_errado(synthetic_ok: ReportInput, calib: CalibrationConfig):
    result = _run("seven_answers_errado.json", synthetic_ok, calib)
    assert result.aggregate.label == AggregateLabel.ERRADO
    assert "noul_ge_limiar:Q_CONTRA" in result.aggregate.reasons


def test_pipeline_revisao(synthetic_ok: ReportInput, calib: CalibrationConfig):
    result = _run("seven_answers_revisao.json", synthetic_ok, calib)
    assert result.aggregate.label == AggregateLabel.REVISAO
    assert "struct_ne_completo" in result.aggregate.reasons


def test_no_invented_answers(synthetic_ok: ReportInput, calib: CalibrationConfig):
    result = _run("seven_answers_certo.json", synthetic_ok, calib)
    raw_answers = result.raw_response["answers"]
    for r in result.results:
        assert r.key.value in raw_answers
        assert r.raw == raw_answers[r.key.value]


def test_transport_fail_closed(synthetic_ok: ReportInput, calib: CalibrationConfig):
    class Boom:
        def post_systemone(self, payload):
            raise ConnectionError("network down")

    with pytest.raises(PipelineError, match="transport"):
        run_pipeline(synthetic_ok, JevClient(Boom()), calib)  # type: ignore[arg-type]


def test_validation_rejects_empty_findings(calib: CalibrationConfig):
    client = JevClient(
        MockJevTransport(path=FIXTURES / "jev_responses" / "seven_answers_certo.json")
    )
    with pytest.raises(PipelineError, match="validation"):
        run_pipeline(
            {"findings": "  ", "impression": "ok", "language": "pt-BR"},
            client,
            calib,
        )


def test_domain_gram_map_answer():
    ans = {
        "type": "score",
        "score": 2.0,
        "confidence": 0.6,
        "probabilities": {},
        "legend": {},
    }
    r = map_answer("Q_GRAM", ans)
    assert r.domain_gram == 3.0  # score + 1


def test_synthetic_fixture_is_pt_br():
    data = json.loads((FIXTURES / "reports" / "synthetic_ok.json").read_text(encoding="utf-8"))
    assert data["language"] == "pt-BR"
    assert "findings" in data and "impression" in data


# --- US2 OpenRouter branch (mock adapter only) ---


def test_openrouter_branch_skipped_on_certo(synthetic_ok: ReportInput, calib: CalibrationConfig):
    adapter = MockCorrectionAdapter(mode="ok")
    path = FIXTURES / "jev_responses" / "seven_answers_certo.json"
    client = JevClient(MockJevTransport(path=path))
    result = run_pipeline(
        synthetic_ok,
        client,
        calib,
        enable_correction=True,
        correction_adapter=adapter,
    )
    assert result.aggregate.label == AggregateLabel.CERTO
    assert result.suggestion is None
    assert adapter.calls == []  # never invoked on certo
    assert result.model_ids["openrouter"] is None


def test_openrouter_branch_fires_on_errado(synthetic_ok: ReportInput, calib: CalibrationConfig):
    adapter = MockCorrectionAdapter(mode="ok")
    path = FIXTURES / "jev_responses" / "seven_answers_errado.json"
    client = JevClient(MockJevTransport(path=path))
    result = run_pipeline(
        synthetic_ok,
        client,
        calib,
        enable_correction=True,
        correction_adapter=adapter,
    )
    assert result.aggregate.label == AggregateLabel.ERRADO
    assert result.suggestion is not None
    assert len(adapter.calls) == 1
    assert adapter.calls[0]["label"] == "errado"
    assert result.suggestion.clinically_signed is False
    assert result.suggestion.clinically_released is False
    assert result.suggestion.adapter_error is None
    assert result.suggestion.issues
    for issue in result.suggestion.issues:
        assert issue.quote
        assert issue.quote in synthetic_ok.findings or issue.quote in synthetic_ok.impression
    assert result.model_ids["openrouter"] == "mock-openrouter"
    # Aggregate preserved
    assert "noul_ge_limiar:Q_CONTRA" in result.aggregate.reasons


def test_openrouter_branch_fires_on_revisao(synthetic_ok: ReportInput, calib: CalibrationConfig):
    adapter = MockCorrectionAdapter(mode="ok")
    path = FIXTURES / "jev_responses" / "seven_answers_revisao.json"
    client = JevClient(MockJevTransport(path=path))
    result = run_pipeline(
        synthetic_ok,
        client,
        calib,
        enable_correction=True,
        correction_adapter=adapter,
    )
    assert result.aggregate.label == AggregateLabel.REVISAO
    assert result.suggestion is not None
    assert len(adapter.calls) == 1
    assert adapter.calls[0]["label"] == "revisao"
    assert result.suggestion.clinically_signed is False
    assert result.suggestion.clinically_released is False


def test_openrouter_disabled_skips_adapter_on_errado(
    synthetic_ok: ReportInput, calib: CalibrationConfig
):
    adapter = MockCorrectionAdapter(mode="ok")
    path = FIXTURES / "jev_responses" / "seven_answers_errado.json"
    client = JevClient(MockJevTransport(path=path))
    result = run_pipeline(
        synthetic_ok,
        client,
        calib,
        enable_correction=False,
        correction_adapter=adapter,
    )
    assert result.aggregate.label == AggregateLabel.ERRADO
    assert result.suggestion is None
    assert adapter.calls == []


def test_openrouter_adapter_error_keeps_aggregate(
    synthetic_ok: ReportInput, calib: CalibrationConfig
):
    adapter = MockCorrectionAdapter(mode="raise_error", error_message="mock timeout")
    path = FIXTURES / "jev_responses" / "seven_answers_errado.json"
    client = JevClient(MockJevTransport(path=path))
    result = run_pipeline(
        synthetic_ok,
        client,
        calib,
        enable_correction=True,
        correction_adapter=adapter,
    )
    assert result.aggregate.label == AggregateLabel.ERRADO
    assert result.suggestion is not None
    assert result.suggestion.adapter_error == "mock timeout"
    assert result.suggestion.issues == []
    assert result.suggestion.clinically_signed is False
    assert result.suggestion.clinically_released is False


def test_openrouter_missing_quote_is_adapter_failure(
    synthetic_ok: ReportInput, calib: CalibrationConfig
):
    adapter = MockCorrectionAdapter(mode="empty_quote")
    path = FIXTURES / "jev_responses" / "seven_answers_revisao.json"
    client = JevClient(MockJevTransport(path=path))
    result = run_pipeline(
        synthetic_ok,
        client,
        calib,
        enable_correction=True,
        correction_adapter=adapter,
    )
    assert result.aggregate.label == AggregateLabel.REVISAO
    assert result.suggestion is not None
    assert result.suggestion.issues == []
    assert result.suggestion.adapter_error is not None
    assert "quote" in result.suggestion.adapter_error.lower()
    assert result.suggestion.clinically_signed is False
    assert result.suggestion.clinically_released is False

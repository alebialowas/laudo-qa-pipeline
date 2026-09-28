"""US2 — OpenRouter correction branch gating and quote validation (mock only)."""

from __future__ import annotations

import pytest

from laudo_qa.models import CorrectionIssue, CorrectionSuggestion, ReportInput
from laudo_qa.openrouter.adapter import (
    SYSTEM_PROMPT_PT,
    LiveOpenRouterAdapter,
    MockCorrectionAdapter,
    force_unsigned,
    map_issues_to_suggestion,
    suggestion_failure,
    validate_issue_quotes,
)


@pytest.fixture
def report() -> ReportInput:
    return ReportInput(
        id="synth-or-001",
        modality="RX Torax",
        findings="Campos pulmonares limpos bilateralmente. Silhueta cardiaca normal.",
        impression="Sem alteracoes significativas.",
        language="pt-BR",
    )


def test_system_prompt_cites_constraints():
    assert "quote" in SYSTEM_PROMPT_PT.lower() or "cite" in SYSTEM_PROMPT_PT.lower()
    assert "não invente" in SYSTEM_PROMPT_PT.lower() or "Nao invente" in SYSTEM_PROMPT_PT
    assert "clinically_signed" in SYSTEM_PROMPT_PT
    assert "clinically_released" in SYSTEM_PROMPT_PT


def test_mock_adapter_ok_quotes_from_text(report: ReportInput):
    adapter = MockCorrectionAdapter(mode="ok")
    sug = adapter.suggest(
        report,
        label="errado",
        keys_fired=["Q_CONTRA"],
        scores={"Q_CONTRA": {"noul": 0.9}},
    )
    assert sug.adapter_error is None
    assert len(sug.issues) == 1
    assert sug.issues[0].key == "Q_CONTRA"
    assert sug.issues[0].quote
    assert sug.issues[0].quote in report.findings
    assert sug.clinically_signed is False
    assert sug.clinically_released is False
    assert len(adapter.calls) == 1


def test_mock_adapter_empty_quote_failure(report: ReportInput):
    adapter = MockCorrectionAdapter(mode="empty_quote")
    sug = adapter.suggest(
        report,
        label="revisao",
        keys_fired=["Q_STRUCT"],
        scores={},
    )
    assert sug.issues == []
    assert sug.adapter_error is not None
    assert "quote" in sug.adapter_error.lower()
    assert sug.clinically_signed is False
    assert sug.clinically_released is False


def test_validate_issue_quotes_rejects_foreign_quote(report: ReportInput):
    bad = [CorrectionIssue(key="Q_CONTRA", quote="anatomia inventada XYZ", fix="x")]
    assert validate_issue_quotes(bad, report) is None


def test_validate_issue_quotes_accepts_real_quote(report: ReportInput):
    quote = "Campos pulmonares limpos"
    ok = [CorrectionIssue(key="Q_CONTRA", quote=quote, fix="revisar")]
    validated = validate_issue_quotes(ok, report)
    assert validated is not None
    assert validated[0].quote == quote


def test_map_issues_forces_unsigned(report: ReportInput):
    issues = [
        {
            "key": "Q_GRAM",
            "quote": "Silhueta cardiaca normal",
            "fix": "Silhueta cardíaca normal",
        }
    ]
    sug = map_issues_to_suggestion(issues, report)
    assert sug.clinically_signed is False
    assert sug.clinically_released is False
    assert sug.adapter_error is None


def test_force_unsigned_overrides_true_flags():
    dirty = CorrectionSuggestion(
        issues=[],
        clinically_signed=True,
        clinically_released=True,
    )
    clean = force_unsigned(dirty)
    assert clean.clinically_signed is False
    assert clean.clinically_released is False


def test_suggestion_failure_empty_issues():
    sug = suggestion_failure("timeout")
    assert sug.issues == []
    assert sug.adapter_error == "timeout"
    assert sug.clinically_signed is False
    assert sug.clinically_released is False


def test_live_adapter_blocked_without_key(report: ReportInput):
    adapter = LiveOpenRouterAdapter(api_key=None)
    sug = adapter.suggest(
        report, label="errado", keys_fired=["Q_CONTRA"], scores={}
    )
    assert sug.adapter_error is not None
    assert "OPENROUTER_API_KEY" in sug.adapter_error


def test_live_adapter_not_implemented_with_key(report: ReportInput):
    adapter = LiveOpenRouterAdapter(api_key="fake-not-used")
    with pytest.raises(NotImplementedError, match="blocked"):
        adapter.suggest(report, label="errado", keys_fired=["Q_CONTRA"], scores={})

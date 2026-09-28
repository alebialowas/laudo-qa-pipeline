"""Smoke/unit tests for Feature 002 web mock helpers (no Streamlit required)."""

from __future__ import annotations

import pytest

from laudo_qa.pipeline import PipelineError
from laudo_qa.webapp import (
    MOCK_JEV_FILES,
    mock_jev_path,
    run_mock_evaluation,
)


def test_mock_jev_paths_exist():
    for label in MOCK_JEV_FILES:
        path = mock_jev_path(label)  # type: ignore[arg-type]
        assert path.is_file(), path


@pytest.mark.parametrize(
    "mock_label,expected",
    [
        ("certo", "certo"),
        ("revisao", "revisao"),
        ("errado", "errado"),
    ],
)
def test_run_mock_evaluation_labels(mock_label: str, expected: str):
    view = run_mock_evaluation(
        "Achados sinteticos sem PHI.",
        "Impressao sintetica sem PHI.",
        modality="US Abdome",
        report_id="synth-web-test",
        mock_label=mock_label,  # type: ignore[arg-type]
        enable_correction=False,
    )
    assert view["label"] == expected
    assert "keys_fired" in view
    assert view["suggestion"] is None


def test_run_mock_evaluation_correction_on_errado():
    view = run_mock_evaluation(
        "Joelho direito com interlinha articular preservada. Sem fratura.",
        "Fratura do planalto tibial esquerdo.",
        mock_label="errado",
        enable_correction=True,
    )
    assert view["label"] == "errado"
    assert view["suggestion"] is not None
    assert view["suggestion"]["clinically_signed"] is False
    assert view["suggestion"]["clinically_released"] is False


def test_run_mock_evaluation_correction_skipped_on_certo():
    view = run_mock_evaluation(
        "Figado homogeneo sintetico.",
        "Sem alteracoes no exame sintetico.",
        mock_label="certo",
        enable_correction=True,
    )
    assert view["label"] == "certo"
    assert view["suggestion"] is None


def test_run_mock_evaluation_rejects_empty_findings():
    with pytest.raises(PipelineError, match="validation"):
        run_mock_evaluation("   ", "impressao ok", mock_label="certo")

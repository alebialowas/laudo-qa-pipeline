"""Production CalibrationConfig stays TBD_calib (SC-006 / FR-009); test doubles only in tests."""

from __future__ import annotations

import ast
import inspect
from io import StringIO
from pathlib import Path

import pytest

from laudo_qa.config import CalibrationConfig
from laudo_qa.jev.client import JevClient, MockJevTransport
from laudo_qa.logging_calib import build_calibration_log, emit_calibration_log, from_pipeline_result
from laudo_qa.models import AggregateLabel, CalibrationLog
from laudo_qa.pipeline import run_pipeline

SRC_ROOT = Path(__file__).resolve().parents[2] / "src" / "laudo_qa"
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"

# Threshold fields that must default to None in production
_THRESHOLD_FIELDS = (
    "limiar_noul",
    "limiar_gram",
    "confidence_floor",
    "noul_uncertainty_halfwidth",
)


def test_production_defaults_are_none_tbd_calib():
    cfg = CalibrationConfig()  # production path — no kwargs
    for name in _THRESHOLD_FIELDS:
        assert getattr(cfg, name) is None, f"{name} must default to None (TBD_calib)"
    assert cfg.allow_uncalibrated is False
    assert cfg.fingerprint() == "TBD_calib"
    assert cfg.is_ready() is False
    with pytest.raises(ValueError, match="TBD_calib"):
        cfg.assert_ready_for_production()


def test_test_doubles_only_inside_tests():
    """Explicit numeric doubles are allowed in tests — not as production defaults."""
    doubles = CalibrationConfig(
        limiar_noul=0.7,
        limiar_gram=2.0,
        confidence_floor=0.5,
        noul_uncertainty_halfwidth=0.1,
    )
    assert doubles.is_ready()
    assert doubles.fingerprint() != "TBD_calib"
    # Production still untouched
    assert CalibrationConfig().limiar_noul is None


def test_src_config_module_has_no_numeric_threshold_defaults():
    """AST-scan config.py: threshold Field defaults must be None (not floats)."""
    config_path = SRC_ROOT / "config.py"
    tree = ast.parse(config_path.read_text(encoding="utf-8"))
    # Find CalibrationConfig class assignments with Field(default=...)
    class_def = next(
        n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "CalibrationConfig"
    )
    for node in class_def.body:
        if not isinstance(node, ast.AnnAssign) or not isinstance(node.target, ast.Name):
            continue
        name = node.target.id
        if name not in _THRESHOLD_FIELDS:
            continue
        # Expect Field(default=None, ...) or bare None
        assert node.value is not None
        if isinstance(node.value, ast.Constant):
            assert node.value.value is None, f"{name} default must be None"
            continue
        if isinstance(node.value, ast.Call):
            # Field(default=None, ...)
            for kw in node.value.keywords:
                if kw.arg == "default":
                    assert isinstance(kw.value, ast.Constant) and kw.value.value is None, (
                        f"{name} Field(default=...) must be None, got {ast.dump(kw.value)}"
                    )
                    break
            else:
                # positional Field(None) — rare
                if node.value.args:
                    arg0 = node.value.args[0]
                    assert isinstance(arg0, ast.Constant) and arg0.value is None


def test_no_hardcoded_limiar_in_production_modules():
    """Production modules under src/laudo_qa must not embed numeric limiar defaults."""
    # Allowlist: only config.py documents TBD; numeric literals in tests/CLI doubles are elsewhere.
    # Scan production package for suspicious assignments like limiar_noul = 0.7
    pattern_names = set(_THRESHOLD_FIELDS)
    offenders: list[str] = []
    for path in SRC_ROOT.rglob("*.py"):
        if path.name in ("cli.py", "webapp.py"):
            # CLI / Streamlit mock UI inject explicit test doubles for --mock-jev path only
            continue
        src = path.read_text(encoding="utf-8")
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, ast.keyword) and node.arg in pattern_names:
                if isinstance(node.value, ast.Constant) and isinstance(node.value.value, (int, float)):
                    offenders.append(f"{path.relative_to(SRC_ROOT)}:{node.lineno} {node.arg}={node.value.value}")
    assert not offenders, "production hardcodes found:\n" + "\n".join(offenders)


def test_calibration_log_emitter_shape(tmp_path: Path):
    log = build_calibration_log(
        label="certo",
        scores={"Q_STRUCT": {"choice": "completo"}},
        keys_fired=[],
        suggestion=None,
        model_ids={"jev": "typesafe/jev-1.13", "openrouter": None},
        report_id="synth-ok-001",
        ts="2026-09-28T00:00:00Z",
    )
    assert isinstance(log, CalibrationLog)
    dumped = log.model_dump()
    for key in ("label", "scores", "keys_fired", "suggestion", "model_ids"):
        assert key in dumped
    assert dumped["label"] == "certo"
    assert dumped["model_ids"]["jev"] == "typesafe/jev-1.13"

    out = tmp_path / "calibration.jsonl"
    buf = StringIO()
    emit_calibration_log(log, path=out, stream=buf)
    assert out.is_file()
    line = out.read_text(encoding="utf-8").strip()
    assert '"label":"certo"' in line or '"label": "certo"' in line.replace(" ", "")
    assert buf.getvalue().strip() == line


def test_pipeline_attaches_calibration_log(synthetic_ok, test_calib, tmp_path: Path):
    path = FIXTURES / "jev_responses" / "seven_answers_certo.json"
    client = JevClient(MockJevTransport(path=path))
    log_path = tmp_path / "calib.jsonl"
    result = run_pipeline(
        synthetic_ok,
        client,
        test_calib,
        calibration_log_path=log_path,
    )
    assert result.calibration_log is not None
    assert result.calibration_log.label == AggregateLabel.CERTO
    assert set(result.calibration_log.model_dump()) >= {
        "label",
        "scores",
        "keys_fired",
        "suggestion",
        "model_ids",
        "ts",
    }
    assert log_path.is_file()
    # from_pipeline_result round-trip
    rebuilt = from_pipeline_result(result)
    assert rebuilt.label == result.calibration_log.label
    assert rebuilt.report_id == synthetic_ok.id

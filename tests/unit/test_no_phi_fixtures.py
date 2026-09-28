"""No-PHI fixture audit (SC-005 / FR-003) — synthetic PT content only."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

FIXTURES_ROOT = Path(__file__).resolve().parents[1] / "fixtures"

FORBIDDEN_PATH_MARKERS = (
    "raw-phi",
    "real-phi",
    "patient-real",
    "phi-real",
)

FORBIDDEN_CONTENT_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("brazilian_cpf", re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")),
    ("cpf_digits_only", re.compile(r"\b\d{11}\b")),
    ("cns_15_digits", re.compile(r"\b\d{15}\b")),
    ("mrn_marker", re.compile(r"\b(MRN|Prontuario|Prontuário)\s*[:=#]?\s*\d{5,}\b", re.I)),
    ("real_phi_marker", re.compile(r"(?<!\bno\s)\bREAL[_ -]?PHI\b", re.I)),
    ("patient_real_marker", re.compile(r"\bpaciente\s+real\b", re.I)),
    ("nome_completo_paciente", re.compile(r"\bnome\s+completo\s+do\s+paciente\b", re.I)),
]

TEXT_SUFFIXES = {".json", ".jsonl", ".txt", ".md", ".csv", ".yaml", ".yml"}


def _iter_fixture_files() -> list[Path]:
    if not FIXTURES_ROOT.is_dir():
        return []
    return sorted(p for p in FIXTURES_ROOT.rglob("*") if p.is_file())


def test_fixtures_root_exists():
    assert FIXTURES_ROOT.is_dir(), f"missing fixtures root: {FIXTURES_ROOT}"


def test_no_forbidden_phi_paths():
    for path in _iter_fixture_files():
        rel = path.relative_to(FIXTURES_ROOT).as_posix().lower()
        for marker in FORBIDDEN_PATH_MARKERS:
            assert marker not in rel, f"forbidden PHI path marker {marker!r} in {rel}"


def test_no_raw_phi_directory():
    raw = FIXTURES_ROOT / "raw-phi"
    assert not raw.exists(), "tests/fixtures/raw-phi/ must not exist (real PHI forbidden)"


@pytest.mark.parametrize(
    "path",
    _iter_fixture_files(),
    ids=lambda p: p.relative_to(FIXTURES_ROOT).as_posix(),
)
def test_fixture_file_has_no_phi_markers(path: Path):
    if path.suffix.lower() not in TEXT_SUFFIXES:
        pytest.skip(f"non-text fixture skipped: {path.name}")
    text = path.read_text(encoding="utf-8")
    for name, pattern in FORBIDDEN_CONTENT_PATTERNS:
        match = pattern.search(text)
        assert match is None, (
            f"forbidden PHI pattern {name!r} in {path.relative_to(FIXTURES_ROOT)}: "
            f"{match.group(0)!r}"
        )


def test_report_fixtures_are_synthetic_pt():
    reports = FIXTURES_ROOT / "reports"
    assert reports.is_dir()
    json_files = sorted(
        p for p in reports.glob("synthetic_*.json") if p.name != "labels.json"
    )
    assert json_files, "expected synthetic_*.json report fixtures"
    for path in json_files:
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data.get("language") == "pt-BR"
        assert "findings" in data and "impression" in data
        assert data["findings"].strip() and data["impression"].strip()
        rid = data.get("id") or ""
        assert rid.startswith("synth-") or rid == "", f"non-synthetic id in {path.name}: {rid!r}"
        for banned_key in ("patient_name", "cpf", "cns", "mrn", "prontuario", "nome_paciente"):
            assert banned_key not in data, f"banned PHI key {banned_key!r} in {path.name}"


def test_labeled_fixtures_cover_certo_revisao_errado():
    labels_path = FIXTURES_ROOT / "reports" / "labels.json"
    assert labels_path.is_file()
    meta = json.loads(labels_path.read_text(encoding="utf-8"))
    labels = set(meta["labels"].values())
    assert labels >= {"certo", "revisao", "errado"}
    for fname, expected in meta["labels"].items():
        path = FIXTURES_ROOT / "reports" / fname
        assert path.is_file(), f"missing labeled fixture {fname}"
        # Filename encodes label for certo/revisao/errado examples
        stem = path.stem
        if expected in ("certo", "revisao", "errado") and stem != "synthetic_ok":
            assert expected in stem, f"{fname} should include label {expected!r} in name"

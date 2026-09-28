"""Shared pytest fixtures — test doubles only; never copy into production defaults."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from laudo_qa.config import CalibrationConfig
from laudo_qa.models import ReportInput

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def test_calib() -> CalibrationConfig:
    """Explicit numeric doubles for tests (NOT production defaults)."""
    return CalibrationConfig(
        limiar_noul=0.7,
        limiar_gram=2.0,
        confidence_floor=0.5,
        noul_uncertainty_halfwidth=0.1,
        allow_uncalibrated=False,
    )


@pytest.fixture
def synthetic_ok() -> ReportInput:
    data = json.loads((FIXTURES / "reports" / "synthetic_ok.json").read_text(encoding="utf-8"))
    return ReportInput.model_validate(data)

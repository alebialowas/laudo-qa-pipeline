"""Calibration thresholds — TBD_calib placeholders; never invent production numbers."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CalibrationConfig(BaseModel):
    """Threshold placeholders. Production defaults stay None (TBD_calib)."""

    model_config = ConfigDict(extra="forbid")

    limiar_noul: float | None = Field(
        default=None,
        description="Noul >= this → errado contributor (TBD_calib)",
    )
    limiar_gram: float | None = Field(
        default=None,
        description="domain_gram <= this → errado (TBD_calib)",
    )
    confidence_floor: float | None = Field(
        default=None,
        description="Choice/Score confidence below → revisao for critical keys (TBD_calib)",
    )
    noul_uncertainty_halfwidth: float | None = Field(
        default=None,
        description="|noul-0.5| <= halfwidth → noul_uncertain for critical Noul keys (TBD_calib)",
    )
    allow_uncalibrated: bool = Field(
        default=False,
        description="Lab/demo escape hatch only — never for production",
    )

    def is_ready(self) -> bool:
        """True when all thresholds are set, or allow_uncalibrated is True."""
        if self.allow_uncalibrated:
            return True
        return all(
            v is not None
            for v in (
                self.limiar_noul,
                self.limiar_gram,
                self.confidence_floor,
                self.noul_uncertainty_halfwidth,
            )
        )

    def assert_ready_for_production(self) -> None:
        """Raise if thresholds unset and not allow_uncalibrated."""
        if not self.is_ready():
            missing = [
                name
                for name, val in (
                    ("limiar_noul", self.limiar_noul),
                    ("limiar_gram", self.limiar_gram),
                    ("confidence_floor", self.confidence_floor),
                    ("noul_uncertainty_halfwidth", self.noul_uncertainty_halfwidth),
                )
                if val is None
            ]
            raise ValueError(
                "Calibration thresholds unset (TBD_calib): "
                + ", ".join(missing)
                + ". Set calibrated values or allow_uncalibrated=True for lab/demo only."
            )

    def fingerprint(self) -> str:
        """Stable id of config values used (or TBD_calib marker)."""
        payload: dict[str, Any] = {
            "limiar_noul": self.limiar_noul,
            "limiar_gram": self.limiar_gram,
            "confidence_floor": self.confidence_floor,
            "noul_uncertainty_halfwidth": self.noul_uncertainty_halfwidth,
            "allow_uncalibrated": self.allow_uncalibrated,
        }
        if all(
            v is None
            for v in (
                self.limiar_noul,
                self.limiar_gram,
                self.confidence_floor,
                self.noul_uncertainty_halfwidth,
            )
        ):
            return "TBD_calib"
        digest = hashlib.sha256(
            json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()[:12]
        return f"calib|{digest}"

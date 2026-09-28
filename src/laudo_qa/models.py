"""Pydantic v2 domain models for laudo text QA."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class AggregateLabel(str, Enum):
    CERTO = "certo"
    REVISAO = "revisao"
    ERRADO = "errado"


class QuestionKey(str, Enum):
    Q_STRUCT = "Q_STRUCT"
    Q_CONTRA = "Q_CONTRA"
    Q_LAT = "Q_LAT"
    Q_RESID = "Q_RESID"
    Q_GRAM = "Q_GRAM"
    Q_AMB = "Q_AMB"
    Q_ACTION = "Q_ACTION"


class AnswerType(str, Enum):
    CHOICE = "choice"
    NOUL = "noul"
    SCORE = "score"


# Image / diagnosis-from-image fields that must be rejected if present on wire
_FORBIDDEN_IMAGE_FIELDS = frozenset(
    {
        "image",
        "images",
        "dicom",
        "pixel_data",
        "diagnosis_from_image",
        "diagnosis_from_images",
        "imaging_diagnosis",
    }
)


class ReportInput(BaseModel):
    """Text-only laudo payload."""

    model_config = ConfigDict(extra="forbid")

    id: str | None = None
    modality: str | None = None
    findings: str
    impression: str
    language: str = "pt-BR"

    @field_validator("findings", "impression")
    @classmethod
    def _non_empty(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("findings and impression must be non-empty")
        return v

    @field_validator("language")
    @classmethod
    def _pt_br_only(cls, v: str) -> str:
        if v != "pt-BR":
            raise ValueError(f"unsupported language: {v!r}; v0 requires 'pt-BR'")
        return v

    @model_validator(mode="before")
    @classmethod
    def _reject_image_fields(cls, data: Any) -> Any:
        if isinstance(data, dict):
            bad = _FORBIDDEN_IMAGE_FIELDS.intersection(data.keys())
            if bad:
                raise ValueError(
                    f"text-only input: reject image/diagnosis-from-image fields: {sorted(bad)}"
                )
        return data


class JevQuestionResult(BaseModel):
    """Normalized per-key view over a TypeSafe answer."""

    model_config = ConfigDict(extra="forbid")

    key: QuestionKey
    type: AnswerType
    choice: str | None = None
    noul: float | None = None
    score: float | None = None
    domain_gram: float | None = None
    confidence: float | None = None
    probabilities: dict[str, float] | None = None
    raw: dict[str, Any] = Field(default_factory=dict)
    schema_incomplete: bool = False


class AggregateResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: AggregateLabel
    keys_fired: list[str]
    scores: dict[str, Any]
    reasons: list[str]
    config_fingerprint: str


class CorrectionIssue(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str
    quote: str
    fix: str


class CorrectionSuggestion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    issues: list[CorrectionIssue] = Field(default_factory=list)
    rewritten_findings: str | None = None
    rewritten_impression: str | None = None
    clinically_signed: bool = False
    clinically_released: bool = False
    adapter_error: str | None = None


class CalibrationLog(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: AggregateLabel
    scores: dict[str, Any]
    keys_fired: list[str]
    suggestion: dict[str, Any] | None = None
    model_ids: dict[str, str | None]
    report_id: str | None = None
    ts: str


def validate_report_input(data: dict[str, Any] | ReportInput) -> ReportInput:
    """Validate and return ReportInput; rejects empty text / non-pt-BR / image fields."""
    if isinstance(data, ReportInput):
        return data
    return ReportInput.model_validate(data)

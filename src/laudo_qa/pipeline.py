"""Orchestrate validate → Jev → aggregate (correction stub no-op for MVP US1)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from laudo_qa.aggregation import aggregate
from laudo_qa.config import CalibrationConfig
from laudo_qa.jev.client import JevClient, TransportError
from laudo_qa.models import (
    AggregateResult,
    CorrectionSuggestion,
    JevQuestionResult,
    ReportInput,
    validate_report_input,
)


@dataclass
class PipelineResult:
    aggregate: AggregateResult
    results: list[JevQuestionResult]
    raw_response: dict[str, Any]
    suggestion: CorrectionSuggestion | None
    model_ids: dict[str, str | None]
    report: ReportInput


class PipelineError(RuntimeError):
    """Fail-closed pipeline error (transport or validation)."""


def run_pipeline(
    report: ReportInput | dict[str, Any],
    client: JevClient,
    config: CalibrationConfig,
    *,
    enable_correction: bool = False,
) -> PipelineResult:
    """
    Validate → state/Jev → aggregate.
    Correction branch is stubbed (no-op) for US1 MVP; enable_correction ignored.
    Transport errors fail closed — no invented scores.
    """
    del enable_correction  # US2 wires this; US1 stub
    try:
        validated = validate_report_input(report)
    except Exception as exc:
        raise PipelineError(f"validation failed: {exc}") from exc

    try:
        results, raw = client.evaluate(validated)
    except TransportError as exc:
        raise PipelineError(f"jev transport failed: {exc}") from exc

    try:
        agg = aggregate(results, config)
    except ValueError as exc:
        raise PipelineError(f"aggregation refused: {exc}") from exc

    model_id = None
    if isinstance(raw, dict):
        mid = raw.get("model")
        model_id = mid if isinstance(mid, str) else None

    return PipelineResult(
        aggregate=agg,
        results=results,
        raw_response=raw,
        suggestion=None,  # correction stub no-op for US1
        model_ids={"jev": model_id or "jev-1.13.0", "openrouter": None},
        report=validated,
    )

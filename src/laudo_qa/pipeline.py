"""Orchestrate validate → Jev → aggregate → optional OpenRouter correction → CalibrationLog (US3)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, TextIO

from laudo_qa.aggregation import aggregate
from laudo_qa.config import CalibrationConfig
from laudo_qa.jev.client import JevClient, TransportError
from laudo_qa.logging_calib import emit_calibration_log, from_pipeline_result
from laudo_qa.models import (
    AggregateLabel,
    AggregateResult,
    CalibrationLog,
    CorrectionSuggestion,
    JevQuestionResult,
    ReportInput,
    validate_report_input,
)
from laudo_qa.openrouter.adapter import (
    CorrectionAdapter,
    force_unsigned,
    suggestion_failure,
)

_CORRIGIVEL = frozenset({AggregateLabel.ERRADO, AggregateLabel.REVISAO})


@dataclass
class PipelineResult:
    aggregate: AggregateResult
    results: list[JevQuestionResult]
    raw_response: dict[str, Any]
    suggestion: CorrectionSuggestion | None
    model_ids: dict[str, str | None]
    report: ReportInput
    calibration_log: CalibrationLog | None = None


class PipelineError(RuntimeError):
    """Fail-closed pipeline error (transport or validation)."""


def run_pipeline(
    report: ReportInput | dict[str, Any],
    client: JevClient,
    config: CalibrationConfig,
    *,
    enable_correction: bool = False,
    correction_adapter: CorrectionAdapter | None = None,
    emit_calibration: bool = True,
    calibration_log_path: Path | str | None = None,
    calibration_stream: TextIO | None = None,
    calibration_stdout: bool = False,
) -> PipelineResult:
    """
    Validate → state/Jev → aggregate → optional correction → CalibrationLog.

    Correction runs only when enable_correction and label ∈ {errado, revisao}.
    Never on certo. Adapter errors keep aggregate intact with suggestion.adapter_error.
    Clinical signature flags always false.

    When ``emit_calibration`` is True (default), a ``CalibrationLog`` is attached
    to the result. Persistence is optional: set ``calibration_log_path`` (JSONL
    under e.g. ``data/``), ``calibration_stream``, and/or ``calibration_stdout``.
    """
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

    suggestion: CorrectionSuggestion | None = None
    openrouter_id: str | None = None

    if enable_correction and agg.label in _CORRIGIVEL:
        suggestion, openrouter_id = _run_correction(
            validated,
            agg,
            correction_adapter,
        )
    # certo or correction disabled → suggestion stays None (adapter never called)

    result = PipelineResult(
        aggregate=agg,
        results=results,
        raw_response=raw,
        suggestion=suggestion,
        model_ids={"jev": model_id or "jev-1.13.0", "openrouter": openrouter_id},
        report=validated,
        calibration_log=None,
    )

    if emit_calibration:
        log = from_pipeline_result(result)
        persist = (
            calibration_log_path is not None
            or calibration_stream is not None
            or calibration_stdout
        )
        if persist:
            emit_calibration_log(
                log,
                path=calibration_log_path,
                stream=calibration_stream,
                also_stdout=calibration_stdout,
            )
        result.calibration_log = log

    return result


def _run_correction(
    report: ReportInput,
    agg: AggregateResult,
    adapter: CorrectionAdapter | None,
) -> tuple[CorrectionSuggestion, str | None]:
    if adapter is None:
        return suggestion_failure("no correction adapter configured"), None

    label = agg.label.value  # "errado" | "revisao"
    assert label in ("errado", "revisao")

    model_id: str | None = getattr(adapter, "model_id", None)
    try:
        raw_suggestion = adapter.suggest(
            report,
            label=label,  # type: ignore[arg-type]
            keys_fired=list(agg.keys_fired),
            scores=dict(agg.scores),
        )
    except Exception as exc:
        # timeout / HTTP / unexpected — keep aggregate; never raise clinical signature
        return suggestion_failure(str(exc)), model_id

    return force_unsigned(raw_suggestion), model_id

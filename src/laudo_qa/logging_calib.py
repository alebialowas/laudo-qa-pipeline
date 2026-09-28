"""Emit CalibrationLog records for later PT labeled calibration (US3).

Writes JSONL under gitignored ``data/`` and/or structured stdout.
Production thresholds stay TBD_calib — this module only records run outputs.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TextIO

from laudo_qa.models import AggregateLabel, AggregateResult, CalibrationLog, CorrectionSuggestion

DEFAULT_JSONL_PATH = Path("data") / "calibration.jsonl"


def _iso_utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def build_calibration_log(
    *,
    label: AggregateLabel | str,
    scores: dict[str, Any],
    keys_fired: list[str],
    suggestion: CorrectionSuggestion | dict[str, Any] | None,
    model_ids: dict[str, str | None],
    report_id: str | None = None,
    ts: str | None = None,
) -> CalibrationLog:
    """Build a CalibrationLog from aggregate/correction outputs."""
    label_enum = label if isinstance(label, AggregateLabel) else AggregateLabel(str(label))
    if suggestion is None:
        suggestion_payload: dict[str, Any] | None = None
    elif isinstance(suggestion, CorrectionSuggestion):
        suggestion_payload = suggestion.model_dump()
    else:
        suggestion_payload = dict(suggestion)

    return CalibrationLog(
        label=label_enum,
        scores=dict(scores),
        keys_fired=list(keys_fired),
        suggestion=suggestion_payload,
        model_ids=dict(model_ids),
        report_id=report_id,
        ts=ts or _iso_utc_now(),
    )


def from_pipeline_result(result: Any, *, ts: str | None = None) -> CalibrationLog:
    """Build CalibrationLog from a PipelineResult (or compatible object)."""
    agg: AggregateResult = result.aggregate
    report_id = None
    report = getattr(result, "report", None)
    if report is not None:
        report_id = getattr(report, "id", None)
    return build_calibration_log(
        label=agg.label,
        scores=agg.scores,
        keys_fired=agg.keys_fired,
        suggestion=getattr(result, "suggestion", None),
        model_ids=getattr(result, "model_ids", {}) or {},
        report_id=report_id,
        ts=ts,
    )


def emit_calibration_log(
    log: CalibrationLog,
    *,
    path: Path | str | None = None,
    stream: TextIO | None = None,
    also_stdout: bool = False,
) -> CalibrationLog:
    """
    Persist/emit one CalibrationLog as a single JSONL line.

    - If ``path`` is set, append to that file (parents created).
    - If ``stream`` is set, write one line to it.
    - If ``also_stdout`` (or neither path nor stream), write to stdout.
    """
    line = json.dumps(log.model_dump(mode="json"), ensure_ascii=False, separators=(",", ":"))
    wrote = False
    if path is not None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
        wrote = True
    if stream is not None:
        stream.write(line + "\n")
        stream.flush()
        wrote = True
    if also_stdout or not wrote:
        sys.stdout.write(line + "\n")
        sys.stdout.flush()
    return log


def emit_from_pipeline(
    result: Any,
    *,
    path: Path | str | None = DEFAULT_JSONL_PATH,
    stream: TextIO | None = None,
    also_stdout: bool = False,
    ts: str | None = None,
) -> CalibrationLog:
    """Build + emit CalibrationLog for a completed pipeline run."""
    log = from_pipeline_result(result, ts=ts)
    return emit_calibration_log(log, path=path, stream=stream, also_stdout=also_stdout)

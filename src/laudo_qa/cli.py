"""CLI entry: laudo-qa run --fixture … --mock-jev [--enable-correction --mock-openrouter]"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer

from laudo_qa.config import CalibrationConfig
from laudo_qa.jev.client import JevClient, MockJevTransport
from laudo_qa.openrouter.adapter import LiveOpenRouterAdapter, MockCorrectionAdapter
from laudo_qa.settings import openrouter_model
from laudo_qa.pipeline import PipelineError, run_pipeline

app = typer.Typer(name="laudo-qa", help="Laudo text QA pipeline (mocked-friendly)", no_args_is_help=True)

DEFAULT_MOCK = Path("tests/fixtures/jev_responses/seven_answers_certo.json")


@app.callback()
def _root() -> None:
    """Text-only laudo QA (pt-BR). Live TypeSafe/OpenRouter blocked until authorized."""


@app.command("run")
def run_cmd(
    fixture: Path = typer.Option(..., "--fixture", help="Path to synthetic ReportInput JSON"),
    mock_jev: bool = typer.Option(False, "--mock-jev", help="Use fixture Jev answers (no live API)"),
    mock_response: Optional[Path] = typer.Option(
        None,
        "--mock-response",
        help="Path to mocked SystemOneResponse JSON (default: seven_answers_certo)",
    ),
    enable_correction: bool = typer.Option(
        False,
        "--enable-correction",
        help="Enable OpenRouter correction branch (errado|revisao only)",
    ),
    mock_openrouter: bool = typer.Option(
        False,
        "--mock-openrouter",
        help="Use MockCorrectionAdapter (no live OpenRouter / no API key)",
    ),
    openrouter_model_opt: Optional[str] = typer.Option(
        None,
        "--openrouter-model",
        help="OpenRouter model id (default: env OPENROUTER_MODEL or openai/gpt-4o-mini)",
    ),
    limiar_noul: Optional[float] = typer.Option(None, help="Test double limiar_noul"),
    limiar_gram: Optional[float] = typer.Option(None, help="Test double limiar_gram"),
    confidence_floor: Optional[float] = typer.Option(None, help="Test double confidence_floor"),
    noul_uncertainty_halfwidth: Optional[float] = typer.Option(
        None, help="Test double noul_uncertainty_halfwidth"
    ),
) -> None:
    """Run gate on a synthetic fixture. Prefer --mock-jev (no live TypeSafe)."""
    if not mock_jev:
        typer.echo(
            "ERROR: live TypeSafe calls blocked until authorized. Use --mock-jev.",
            err=True,
        )
        raise typer.Exit(code=2)

    if enable_correction and not mock_openrouter:
        typer.echo(
            "ERROR: live OpenRouter calls blocked until authorized. "
            "Use --mock-openrouter with --enable-correction. "
            f"Configured model={openrouter_model(openrouter_model_opt)!r} "
            "(set OPENROUTER_API_KEY + OPENROUTER_MODEL as Codespaces secrets).",
            err=True,
        )
        raise typer.Exit(code=2)

    report_data = json.loads(fixture.read_text(encoding="utf-8"))
    resp_path = mock_response or DEFAULT_MOCK
    if not resp_path.exists():
        typer.echo(f"ERROR: mock response not found: {resp_path}", err=True)
        raise typer.Exit(code=1)

    # CLI mock path injects explicit test doubles (NOT production defaults / TBD_calib)
    cfg = CalibrationConfig(
        limiar_noul=0.7 if limiar_noul is None else limiar_noul,
        limiar_gram=2.0 if limiar_gram is None else limiar_gram,
        confidence_floor=0.5 if confidence_floor is None else confidence_floor,
        noul_uncertainty_halfwidth=(
            0.1 if noul_uncertainty_halfwidth is None else noul_uncertainty_halfwidth
        ),
        allow_uncalibrated=False,
    )

    client = JevClient(MockJevTransport(path=resp_path))
    model_id = openrouter_model(openrouter_model_opt)
    adapter = None
    if enable_correction:
        if mock_openrouter:
            adapter = MockCorrectionAdapter(model_id=model_id)
        else:
            # Live path still blocked inside LiveOpenRouterAdapter until authorized
            adapter = LiveOpenRouterAdapter(model=model_id)
    calib_path = Path("data") / "calibration.jsonl"
    try:
        result = run_pipeline(
            report_data,
            client,
            cfg,
            enable_correction=enable_correction,
            correction_adapter=adapter,
            calibration_log_path=calib_path,
        )
    except PipelineError as exc:
        typer.echo(f"ERROR: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    out: dict = {
        "label": result.aggregate.label.value,
        "keys_fired": result.aggregate.keys_fired,
        "reasons": result.aggregate.reasons,
        "scores": result.aggregate.scores,
        "config_fingerprint": result.aggregate.config_fingerprint,
        "model_ids": result.model_ids,
        "openrouter_model": model_id,
    }
    if result.suggestion is not None:
        out["suggestion"] = result.suggestion.model_dump()
    if result.calibration_log is not None:
        out["calibration_log"] = result.calibration_log.model_dump(mode="json")
        out["calibration_log_path"] = str(calib_path)
    typer.echo(json.dumps(out, ensure_ascii=False, indent=2))


def main() -> None:
    app()


if __name__ == "__main__":
    main()

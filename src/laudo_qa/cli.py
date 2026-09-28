"""CLI entry: laudo-qa run --fixture … --mock-jev"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

import typer

from laudo_qa.config import CalibrationConfig
from laudo_qa.jev.client import JevClient, MockJevTransport
from laudo_qa.pipeline import PipelineError, run_pipeline

app = typer.Typer(name="laudo-qa", help="Laudo text QA pipeline (mocked-friendly)", no_args_is_help=True)

DEFAULT_MOCK = Path("tests/fixtures/jev_responses/seven_answers_certo.json")


@app.callback()
def _root() -> None:
    """Text-only laudo QA (pt-BR). Live TypeSafe blocked until authorized."""


@app.command("run")
def run_cmd(
    fixture: Path = typer.Option(..., "--fixture", help="Path to synthetic ReportInput JSON"),
    mock_jev: bool = typer.Option(False, "--mock-jev", help="Use fixture Jev answers (no live API)"),
    mock_response: Optional[Path] = typer.Option(
        None,
        "--mock-response",
        help="Path to mocked SystemOneResponse JSON (default: seven_answers_certo)",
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
    try:
        result = run_pipeline(report_data, client, cfg)
    except PipelineError as exc:
        typer.echo(f"ERROR: {exc}", err=True)
        raise typer.Exit(code=1) from exc

    out = {
        "label": result.aggregate.label.value,
        "keys_fired": result.aggregate.keys_fired,
        "reasons": result.aggregate.reasons,
        "scores": result.aggregate.scores,
        "config_fingerprint": result.aggregate.config_fingerprint,
        "model_ids": result.model_ids,
    }
    typer.echo(json.dumps(out, ensure_ascii=False, indent=2))


def main() -> None:
    app()


if __name__ == "__main__":
    main()

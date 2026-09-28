"""Streamlit mock UI for laudo text QA (Feature 002).

Helpers are importable without Streamlit. Live TypeSafe/OpenRouter stay blocked —
only MockJevTransport + MockCorrectionAdapter are used.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from laudo_qa.config import CalibrationConfig
from laudo_qa.jev.client import JevClient, MockJevTransport
from laudo_qa.openrouter.adapter import MockCorrectionAdapter
from laudo_qa.pipeline import PipelineError, PipelineResult, run_pipeline

MockLabel = Literal["certo", "revisao", "errado"]

_REPO_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_FIXTURES = _REPO_ROOT / "tests" / "fixtures" / "jev_responses"

MOCK_JEV_FILES: dict[MockLabel, str] = {
    "certo": "seven_answers_certo.json",
    "revisao": "seven_answers_revisao.json",
    "errado": "seven_answers_errado.json",
}

# Synthetic placeholders for the form (PHI-free).
EXAMPLE_FINDINGS = (
    "Figado de morfologia e ecotextura preservadas. "
    "Vesicula biliar sem calculos. Rins com dimensoes normais."
)
EXAMPLE_IMPRESSION = (
    "Ultrassonografia de abdome sem alteracoes significativas no exame sintetico."
)


def repo_root() -> Path:
    return _REPO_ROOT


def mock_jev_path(
    mock_label: MockLabel,
    *,
    fixtures_dir: Path | None = None,
) -> Path:
    """Resolve fixture path for a mock aggregate scenario."""
    base = fixtures_dir if fixtures_dir is not None else _DEFAULT_FIXTURES
    return Path(base) / MOCK_JEV_FILES[mock_label]


def demo_calibration_config() -> CalibrationConfig:
    """Same injectable test doubles as CLI ``--mock-jev`` (not production TBD_calib)."""
    return CalibrationConfig(
        limiar_noul=0.7,
        limiar_gram=2.0,
        confidence_floor=0.5,
        noul_uncertainty_halfwidth=0.1,
        allow_uncalibrated=False,
    )


def result_to_view(result: PipelineResult) -> dict[str, Any]:
    """Serializable view for UI / tests (no secrets)."""
    out: dict[str, Any] = {
        "label": result.aggregate.label.value,
        "keys_fired": list(result.aggregate.keys_fired),
        "reasons": list(result.aggregate.reasons),
        "scores": dict(result.aggregate.scores),
        "config_fingerprint": result.aggregate.config_fingerprint,
        "model_ids": dict(result.model_ids),
        "suggestion": None,
    }
    if result.suggestion is not None:
        out["suggestion"] = result.suggestion.model_dump()
    return out


def run_mock_evaluation(
    findings: str,
    impression: str,
    *,
    modality: str | None = None,
    report_id: str | None = None,
    mock_label: MockLabel = "certo",
    enable_correction: bool = False,
    fixtures_dir: Path | None = None,
    emit_calibration: bool = False,
) -> dict[str, Any]:
    """
    Run pipeline with mock Jev (+ optional mock OpenRouter).

    Equivalent to CLI ``--mock-jev`` and optionally
    ``--enable-correction --mock-openrouter``. Never opens live HTTP.
    """
    if mock_label not in MOCK_JEV_FILES:
        raise ValueError(f"unknown mock_label: {mock_label!r}")

    report: dict[str, Any] = {
        "findings": findings,
        "impression": impression,
        "language": "pt-BR",
    }
    if modality and modality.strip():
        report["modality"] = modality.strip()
    if report_id and report_id.strip():
        report["id"] = report_id.strip()

    path = mock_jev_path(mock_label, fixtures_dir=fixtures_dir)
    if not path.is_file():
        raise FileNotFoundError(f"mock Jev fixture not found: {path}")

    client = JevClient(MockJevTransport(path=path))
    adapter = MockCorrectionAdapter(model_id="mock-openrouter") if enable_correction else None

    result = run_pipeline(
        report,
        client,
        demo_calibration_config(),
        enable_correction=enable_correction,
        correction_adapter=adapter,
        emit_calibration=emit_calibration,
    )
    return result_to_view(result)


def _label_emoji(label: str) -> str:
    return {"certo": "✅", "revisao": "⚠️", "errado": "❌"}.get(label, "•")


def main() -> None:
    """Streamlit entry — requires optional ``ui`` extra (streamlit)."""
    try:
        import streamlit as st
    except ImportError as exc:
        raise SystemExit(
            "Streamlit is not installed. Run: pip install -e '.[ui]'\n"
            f"Original error: {exc}"
        ) from exc

    st.set_page_config(
        page_title="Laudo QA (mock)",
        page_icon="📋",
        layout="centered",
    )
    st.title("Laudo QA — avaliação mock")
    st.warning(
        "**Somente texto sintético.** Não cole dados reais de pacientes (PHI). "
        "APIs ao vivo (TypeSafe / OpenRouter) permanecem bloqueadas — "
        "esta UI usa apenas fixtures mock."
    )
    st.caption(
        "Pipeline mock equivalente a `laudo-qa run --mock-jev` "
        "(+ opcional `--enable-correction --mock-openrouter`)."
    )

    with st.form("qa_form"):
        findings = st.text_area("Achados (findings) *", value=EXAMPLE_FINDINGS, height=160)
        impression = st.text_area(
            "Impressão / conclusão (impression) *",
            value=EXAMPLE_IMPRESSION,
            height=100,
        )
        col1, col2 = st.columns(2)
        with col1:
            modality = st.text_input("Modalidade (opcional)", value="US Abdome")
        with col2:
            report_id = st.text_input("ID (opcional)", value="synth-ui-001")
        mock_label = st.selectbox(
            "Cenário mock Jev (fixture)",
            options=["certo", "revisao", "errado"],
            index=0,
            help="Escolhe qual fixture de respostas Jev usar (o texto do formulário é validado, "
            "mas o rótulo agregado vem da fixture selecionada).",
        )
        enable_correction = st.checkbox(
            "Sugestão de correção mock (só em errado|revisao)",
            value=True,
        )
        submitted = st.form_submit_button("Avaliar (mock)", type="primary")

    if not submitted:
        return

    if not (findings or "").strip() or not (impression or "").strip():
        st.error("Preencha findings e impression (texto não vazio).")
        return

    try:
        view = run_mock_evaluation(
            findings,
            impression,
            modality=modality or None,
            report_id=report_id or None,
            mock_label=mock_label,  # type: ignore[arg-type]
            enable_correction=enable_correction,
        )
    except PipelineError as exc:
        st.error(f"Falha no pipeline: {exc}")
        return
    except (FileNotFoundError, ValueError) as exc:
        st.error(str(exc))
        return

    label = view["label"]
    st.markdown(f"## {_label_emoji(label)} Rótulo: `{label}`")

    with st.expander("Detalhes (keys / reasons / scores)", expanded=False):
        st.write("**keys_fired:**", view["keys_fired"] or "(nenhuma)")
        st.write("**reasons:**", view["reasons"] or "(nenhuma)")
        st.json({"scores": view["scores"], "model_ids": view["model_ids"]})

    suggestion = view.get("suggestion")
    if suggestion and label in ("errado", "revisao"):
        st.subheader("Sugestão de correção (mock)")
        if suggestion.get("adapter_error"):
            st.warning(f"adapter_error: {suggestion['adapter_error']}")
        issues = suggestion.get("issues") or []
        if issues:
            for issue in issues:
                st.markdown(
                    f"- **{issue.get('key', '?')}** — quote: _{issue.get('quote', '')}_ "
                    f"→ {issue.get('fix', '')}"
                )
        if suggestion.get("rewritten_findings"):
            st.text_area(
                "Achados reescritos (mock)",
                value=suggestion["rewritten_findings"],
                height=120,
                disabled=True,
            )
        if suggestion.get("rewritten_impression"):
            st.text_area(
                "Impressão reescrita (mock)",
                value=suggestion["rewritten_impression"],
                height=80,
                disabled=True,
            )
        st.caption(
            "Flags clínicas: clinically_signed / clinically_released = false "
            "(nunca assinatura clínica nesta UI)."
        )
    elif enable_correction and label == "certo":
        st.info("Correção mock não é acionada quando o rótulo é `certo`.")


if __name__ == "__main__":
    main()

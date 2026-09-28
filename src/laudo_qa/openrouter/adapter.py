"""OpenRouter correction adapter — application Protocol + mock (no live HTTP).

Vendor wire format is adapter-private (see contracts/openrouter-adapter.md).
This module exposes only the application Protocol and CorrectionSuggestion DTO mapping.
"""

from __future__ import annotations

import os
from typing import Any, Literal, Protocol, runtime_checkable

from laudo_qa.models import CorrectionIssue, CorrectionSuggestion, ReportInput

LabelCorrigivel = Literal["errado", "revisao"]

# System role for PT laudo text editor (constitution IV / contract).
SYSTEM_PROMPT_PT = (
    "Você é um editor de texto de laudos radiológicos em português (pt-BR). "
    "Corrija apenas inconsistências e gramática no texto fornecido. "
    "Para cada problema, cite um trecho (quote) literal do laudo de entrada. "
    "Não invente achados, anatomia ou diagnósticos ausentes do texto. "
    "Nunca assine, libere ou autorize clinicamente o laudo — "
    "clinically_signed e clinically_released devem permanecer false."
)


def build_user_payload(
    report: ReportInput,
    *,
    label: LabelCorrigivel,
    keys_fired: list[str],
    scores: dict[str, Any],
) -> dict[str, Any]:
    """Application-level user payload (not vendor wire fields)."""
    return {
        "findings": report.findings,
        "impression": report.impression,
        "modality": report.modality,
        "language": report.language,
        "label": label,
        "keys_fired": list(keys_fired),
        "scores": dict(scores),
    }


def report_text_corpus(report: ReportInput) -> str:
    """Concatenated source text for quote validation."""
    parts = [report.findings, report.impression]
    if report.modality:
        parts.append(report.modality)
    return "\n".join(parts)


def force_unsigned(suggestion: CorrectionSuggestion) -> CorrectionSuggestion:
    """Never allow clinical sign/release flags (constitution IV)."""
    return suggestion.model_copy(
        update={"clinically_signed": False, "clinically_released": False}
    )


def suggestion_failure(error: str) -> CorrectionSuggestion:
    """Fail-soft suggestion: keep aggregate path intact; never sign/release."""
    return CorrectionSuggestion(
        issues=[],
        rewritten_findings=None,
        rewritten_impression=None,
        clinically_signed=False,
        clinically_released=False,
        adapter_error=error,
    )


def validate_issue_quotes(
    issues: list[CorrectionIssue],
    report: ReportInput,
) -> list[CorrectionIssue] | None:
    """
    Every issue MUST include a non-empty quote drawn from input text.
    Returns validated issues, or None if any issue fails (caller marks adapter_error).
    """
    corpus = report_text_corpus(report)
    validated: list[CorrectionIssue] = []
    for issue in issues:
        quote = (issue.quote or "").strip()
        if not quote:
            return None
        if quote not in corpus:
            return None
        validated.append(
            CorrectionIssue(key=issue.key, quote=quote, fix=issue.fix or "")
        )
    return validated


def map_issues_to_suggestion(
    issues: list[CorrectionIssue] | list[dict[str, Any]],
    report: ReportInput,
    *,
    rewritten_findings: str | None = None,
    rewritten_impression: str | None = None,
    adapter_error: str | None = None,
) -> CorrectionSuggestion:
    """
    Conservatively map opaque issue dicts/models into CorrectionSuggestion.
    Missing/invalid quotes → adapter_error with empty issues.
    Clinical flags always false.
    """
    if adapter_error:
        return suggestion_failure(adapter_error)

    normalized: list[CorrectionIssue] = []
    for raw in issues:
        if isinstance(raw, CorrectionIssue):
            normalized.append(raw)
        else:
            normalized.append(
                CorrectionIssue(
                    key=str(raw.get("key", "")),
                    quote=str(raw.get("quote", "")),
                    fix=str(raw.get("fix", "")),
                )
            )

    checked = validate_issue_quotes(normalized, report)
    if checked is None:
        return suggestion_failure("adapter/prompt failure: missing or invalid quote")

    return force_unsigned(
        CorrectionSuggestion(
            issues=checked,
            rewritten_findings=rewritten_findings,
            rewritten_impression=rewritten_impression,
            clinically_signed=False,
            clinically_released=False,
            adapter_error=None,
        )
    )


@runtime_checkable
class CorrectionAdapter(Protocol):
    """Opaque correction adapter (OpenRouter behind this boundary)."""

    def suggest(
        self,
        report: ReportInput,
        *,
        label: LabelCorrigivel,
        keys_fired: list[str],
        scores: dict[str, Any],
    ) -> CorrectionSuggestion:
        """Return suggestion; on failure set adapter_error — never raise clinical signature."""
        ...


class MockCorrectionAdapter:
    """
    Deterministic mock for tests — NO live OpenRouter calls, NO API key required.

    Modes:
    - default: one quote-cited issue per keys_fired entry (quotes from findings)
    - empty_quote: produce issues with empty quotes → mapping failure path
    - raise_error: raise to exercise pipeline fail-soft
    - adapter_error: return suggestion_failure directly
    """

    def __init__(
        self,
        *,
        mode: Literal["ok", "empty_quote", "raise_error", "adapter_error"] = "ok",
        model_id: str | None = "mock-openrouter",
        error_message: str = "mock adapter error",
    ) -> None:
        self.mode = mode
        self.model_id = model_id
        self.error_message = error_message
        self.calls: list[dict[str, Any]] = []

    def suggest(
        self,
        report: ReportInput,
        *,
        label: LabelCorrigivel,
        keys_fired: list[str],
        scores: dict[str, Any],
    ) -> CorrectionSuggestion:
        self.calls.append(
            {
                "label": label,
                "keys_fired": list(keys_fired),
                "scores": dict(scores),
                "report_id": report.id,
            }
        )
        # Touch payload builder (documents contract shape for mock path)
        _ = build_user_payload(
            report, label=label, keys_fired=keys_fired, scores=scores
        )
        _ = SYSTEM_PROMPT_PT
        _ = os.environ.get("OPENROUTER_API_KEY")  # contract: read from env; unused in mock

        if self.mode == "raise_error":
            raise TimeoutError(self.error_message)
        if self.mode == "adapter_error":
            return suggestion_failure(self.error_message)

        # Pick a stable quote from findings (must be non-empty substring)
        findings = report.findings.strip()
        quote = findings[:40] if len(findings) >= 8 else findings
        if not quote:
            return suggestion_failure("adapter/prompt failure: empty report text")

        raw_issues: list[dict[str, Any]] = []
        keys = keys_fired or ["Q_ACTION"]
        for key in keys:
            if self.mode == "empty_quote":
                raw_issues.append({"key": key, "quote": "", "fix": "revisar trecho"})
            else:
                raw_issues.append(
                    {
                        "key": key,
                        "quote": quote,
                        "fix": f"Revisar trecho relacionado a {key} (sugestão assistiva).",
                    }
                )

        return map_issues_to_suggestion(raw_issues, report)


class LiveOpenRouterAdapter:
    """
    Placeholder live adapter — intentionally not callable until authorized.

    Reads OPENROUTER_API_KEY and OPENROUTER_MODEL from env (Codespaces secrets / .env).
    Model can also be passed explicitly (CLI --openrouter-model).
    Raises NotImplementedError so callers never accidentally hit a live network.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        model: str | None = None,
    ) -> None:
        from laudo_qa.settings import openrouter_api_key, openrouter_model

        self.api_key = api_key if api_key is not None else openrouter_api_key()
        self.model = openrouter_model(model)

    def suggest(
        self,
        report: ReportInput,
        *,
        label: LabelCorrigivel,
        keys_fired: list[str],
        scores: dict[str, Any],
    ) -> CorrectionSuggestion:
        if not self.api_key:
            return suggestion_failure("OPENROUTER_API_KEY not set")
        # Opaque: no invented vendor wire fields in-repo (research R4).
        # model is reserved for the future live HTTP call: self.model
        raise NotImplementedError(
            "Live OpenRouter calls blocked until authorized; use MockCorrectionAdapter"
            f" (configured model={self.model!r})"
        )

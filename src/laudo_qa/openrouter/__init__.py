"""OpenRouter correction adapter (US2 — mock/adapter only; no live calls)."""

from laudo_qa.openrouter.adapter import (
    SYSTEM_PROMPT_PT,
    CorrectionAdapter,
    LiveOpenRouterAdapter,
    MockCorrectionAdapter,
    build_user_payload,
    force_unsigned,
    map_issues_to_suggestion,
    suggestion_failure,
    validate_issue_quotes,
)

__all__ = [
    "SYSTEM_PROMPT_PT",
    "CorrectionAdapter",
    "LiveOpenRouterAdapter",
    "MockCorrectionAdapter",
    "build_user_payload",
    "force_unsigned",
    "map_issues_to_suggestion",
    "suggestion_failure",
    "validate_issue_quotes",
]

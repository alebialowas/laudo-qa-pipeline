"""Runtime settings from environment (Codespaces secrets / .env)."""

from __future__ import annotations

import os

# Default OpenRouter model id (override with OPENROUTER_MODEL or --openrouter-model).
DEFAULT_OPENROUTER_MODEL = "openai/gpt-4o-mini"


def openrouter_api_key() -> str | None:
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    return key or None


def openrouter_model(override: str | None = None) -> str:
    if override and override.strip():
        return override.strip()
    env = os.environ.get("OPENROUTER_MODEL", "").strip()
    return env or DEFAULT_OPENROUTER_MODEL

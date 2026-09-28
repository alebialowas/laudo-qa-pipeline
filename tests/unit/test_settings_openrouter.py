"""OPENROUTER_MODEL / API key settings (Codespaces env)."""

from __future__ import annotations

import os

from laudo_qa.openrouter.adapter import LiveOpenRouterAdapter
from laudo_qa.settings import DEFAULT_OPENROUTER_MODEL, openrouter_api_key, openrouter_model


def test_openrouter_model_default(monkeypatch):
    monkeypatch.delenv("OPENROUTER_MODEL", raising=False)
    assert openrouter_model() == DEFAULT_OPENROUTER_MODEL


def test_openrouter_model_env(monkeypatch):
    monkeypatch.setenv("OPENROUTER_MODEL", "anthropic/claude-3.5-sonnet")
    assert openrouter_model() == "anthropic/claude-3.5-sonnet"


def test_openrouter_model_cli_override(monkeypatch):
    monkeypatch.setenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
    assert openrouter_model("google/gemini-2.0-flash-001") == "google/gemini-2.0-flash-001"


def test_live_adapter_holds_model_and_key(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test")
    monkeypatch.setenv("OPENROUTER_MODEL", "openai/gpt-4o")
    adapter = LiveOpenRouterAdapter()
    assert adapter.api_key == "sk-test"
    assert adapter.model == "openai/gpt-4o"


def test_openrouter_api_key_empty(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "  ")
    assert openrouter_api_key() is None

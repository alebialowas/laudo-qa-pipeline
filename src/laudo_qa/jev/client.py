"""TypeSafe Jev client — POST /v1/systemone (documented fields only)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Protocol

import httpx

from laudo_qa.jev.questions import JEV_MODEL, QUESTION_KEYS, build_systemone_request
from laudo_qa.jev.state import build_state
from laudo_qa.models import AnswerType, JevQuestionResult, QuestionKey, ReportInput

TYPESAFE_URL = "https://api.typesafe.ai/v1/systemone"


class TransportError(RuntimeError):
    """HTTP/timeout/transport failure — do not invent scores."""


class JevTransport(Protocol):
    def post_systemone(self, payload: dict[str, Any]) -> dict[str, Any]:
        ...


class HttpxJevTransport:
    """Live httpx transport (blocked until authorized — prefer mocks in MVP)."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str = TYPESAFE_URL,
        timeout: float = 60.0,
    ) -> None:
        self.api_key = api_key if api_key is not None else os.environ.get("TYPESAFE_API_KEY", "")
        self.base_url = base_url
        self.timeout = timeout

    def post_systemone(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.api_key:
            raise TransportError("TYPESAFE_API_KEY missing; refuse live call")
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(
                    self.base_url,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )
                resp.raise_for_status()
                return resp.json()
        except httpx.TimeoutException as exc:
            raise TransportError(f"TypeSafe timeout: {exc}") from exc
        except httpx.HTTPError as exc:
            raise TransportError(f"TypeSafe HTTP error: {exc}") from exc


class MockJevTransport:
    """Fixture-backed mock — no live network."""

    def __init__(self, response: dict[str, Any] | None = None, path: str | Path | None = None):
        if response is not None:
            self._response = response
        elif path is not None:
            self._response = json.loads(Path(path).read_text(encoding="utf-8"))
        else:
            raise ValueError("MockJevTransport requires response or path")

    def post_systemone(self, payload: dict[str, Any]) -> dict[str, Any]:
        # Validate request shape lightly; return fixture unchanged
        if payload.get("model") != JEV_MODEL:
            raise TransportError(f"unexpected model pin: {payload.get('model')!r}")
        qs = payload.get("questions") or {}
        missing = [k for k in QUESTION_KEYS if k not in qs]
        if missing:
            raise TransportError(f"request missing questions: {missing}")
        return self._response


def map_answer(key: str, answer: dict[str, Any] | None) -> JevQuestionResult:
    """Map a SystemOne answer object to JevQuestionResult. domain_gram = score + 1 for Q_GRAM."""
    qkey = QuestionKey(key)
    if not isinstance(answer, dict) or "type" not in answer:
        return JevQuestionResult(
            key=qkey,
            type=AnswerType.NOUL,  # placeholder type; marked incomplete
            raw=answer if isinstance(answer, dict) else {},
            schema_incomplete=True,
        )

    atype = AnswerType(answer["type"])
    choice = answer.get("choice")
    noul = answer.get("noul")
    score = answer.get("score")
    confidence = answer.get("confidence")
    probabilities = answer.get("probabilities")
    domain_gram: float | None = None
    incomplete = False

    if atype == AnswerType.NOUL:
        if not isinstance(noul, (int, float)):
            incomplete = True
        confidence = None  # Noul has no confidence
    elif atype == AnswerType.CHOICE:
        if not isinstance(choice, str) or not choice:
            incomplete = True
    elif atype == AnswerType.SCORE:
        if not isinstance(score, (int, float)):
            incomplete = True
        else:
            # Domain convention: domain_gram = TypeSafe score + 1 (1–5 scale)
            domain_gram = float(score) + 1.0

    if key == "Q_GRAM" and atype == AnswerType.SCORE and domain_gram is None and not incomplete:
        if isinstance(score, (int, float)):
            domain_gram = float(score) + 1.0

    return JevQuestionResult(
        key=qkey,
        type=atype,
        choice=choice if isinstance(choice, str) else None,
        noul=float(noul) if isinstance(noul, (int, float)) else None,
        score=float(score) if isinstance(score, (int, float)) else None,
        domain_gram=domain_gram,
        confidence=float(confidence) if isinstance(confidence, (int, float)) else None,
        probabilities=probabilities if isinstance(probabilities, dict) else None,
        raw=dict(answer),
        schema_incomplete=incomplete,
    )


class JevClient:
    """Build request, call transport, map answers."""

    def __init__(self, transport: JevTransport) -> None:
        self.transport = transport

    def build_request(self, report: ReportInput) -> dict[str, Any]:
        return build_systemone_request(build_state(report))

    def evaluate(self, report: ReportInput) -> tuple[list[JevQuestionResult], dict[str, Any]]:
        payload = self.build_request(report)
        try:
            response = self.transport.post_systemone(payload)
        except TransportError:
            raise
        except Exception as exc:  # noqa: BLE001 — surface as transport
            raise TransportError(str(exc)) from exc

        answers = response.get("answers")
        if not isinstance(answers, dict):
            raise TransportError("SystemOne response missing answers map")

        results: list[JevQuestionResult] = []
        for key in QUESTION_KEYS:
            results.append(map_answer(key, answers.get(key)))

        return results, response

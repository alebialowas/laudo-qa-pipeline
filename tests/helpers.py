"""Test helpers (not production)."""

from __future__ import annotations

import json
from pathlib import Path

from laudo_qa.jev.client import map_answer
from laudo_qa.jev.questions import QUESTION_KEYS
from laudo_qa.models import JevQuestionResult

FIXTURES = Path(__file__).parent / "fixtures"


def load_jev_results(name: str) -> list[JevQuestionResult]:
    raw = json.loads((FIXTURES / "jev_responses" / name).read_text(encoding="utf-8"))
    answers = raw["answers"]
    return [map_answer(k, answers[k]) for k in QUESTION_KEYS]

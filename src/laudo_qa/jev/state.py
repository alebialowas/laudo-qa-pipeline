"""Build Jev state string from ReportInput (Achados + Impressão [+ Modalidade])."""

from __future__ import annotations

from laudo_qa.models import ReportInput


def build_state(report: ReportInput) -> str:
    """Concatenate labeled sections for SystemOne `state` (documented string form)."""
    parts = [
        f"Achados:\n{report.findings.strip()}",
        f"Impressão:\n{report.impression.strip()}",
    ]
    if report.modality and report.modality.strip():
        parts.append(f"Modalidade:\n{report.modality.strip()}")
    return "\n\n".join(parts)

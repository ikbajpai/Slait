"""Generate human-readable justification text for each category score."""

from __future__ import annotations

from slait.models.analysis import LLMAssessment
from slait.models.evaluation import CategoryScore


def generate_justification(score: CategoryScore, llm_assessment: LLMAssessment | None) -> str:
    """Write 2–4 sentence justification for a category score."""
    if not score.applicable:
        return score.justification  # Already set ("N/A — ...")

    label = _score_label(score.score)
    lines: list[str] = []

    # Opening: score label
    lines.append(f"Score: {score.score}/5 ({label}).")

    # Use LLM reasoning if available (it's more nuanced)
    if llm_assessment and llm_assessment.assessment:
        lines.append(llm_assessment.assessment)
    else:
        # Fall back to rule-based evidence
        if score.positive_evidence:
            lines.append(f"Strengths: {'; '.join(score.positive_evidence[:2])}.")
        if score.negative_evidence:
            lines.append(f"Weaknesses: {'; '.join(score.negative_evidence[:2])}.")

    if not lines[1:]:
        lines.append("Insufficient evidence for detailed justification.")

    return " ".join(lines)


def _score_label(score: int) -> str:
    return {1: "Poor", 2: "Below Average", 3: "Adequate", 4: "Good", 5: "Excellent"}.get(score, "")

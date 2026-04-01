"""Markdown output formatter."""

from __future__ import annotations

from pathlib import Path

from slait.models.evaluation import EvaluationResult
from slait.models.transcript import StructuredTranscript

name = "markdown"
file_extension = ".md"

_SCORE_BAR = {1: "█░░░░", 2: "██░░░", 3: "███░░", 4: "████░", 5: "█████"}


def format(evaluation: EvaluationResult, transcript: StructuredTranscript) -> str:  # noqa: A001
    lines: list[str] = []
    meta = transcript.session_metadata
    source_name = Path(evaluation.source_path).name if evaluation.source_path else "Unknown"

    # Header
    lines += [
        f"# SLAIT Evaluation Report",
        f"",
        f"**Source:** `{source_name}`  ",
        f"**Turns:** {meta.total_turns} ({meta.user_turns} user, {meta.assistant_turns} assistant)  ",
        f"**Tool Calls:** {meta.total_tool_calls} | **Code Blocks:** {meta.total_code_blocks}",
        "",
    ]

    # Overall score
    bar = _SCORE_BAR.get(round(evaluation.overall_score), "?????")
    lines += [
        "## Overall Score",
        "",
        f"**{evaluation.overall_score}/5** — {evaluation.overall_label.value}  ",
        f"Confidence: {evaluation.confidence.value.capitalize()}",
        f"`{bar}` {evaluation.overall_score}/5",
        "",
    ]

    # Summary
    if evaluation.qualitative_summary:
        lines += ["## Summary", "", evaluation.qualitative_summary, ""]

    # Category table
    lines += ["## Category Breakdown", ""]
    lines.append("| Category | Score | Bar | Weight |")
    lines.append("|----------|------:|-----|--------|")
    for cs in evaluation.category_scores:
        if cs.applicable:
            bar = _SCORE_BAR.get(cs.score, "?????")
            lines.append(f"| {cs.display_name} | {cs.score}/5 | `{bar}` | {cs.weight:.0%} |")
        else:
            lines.append(f"| {cs.display_name} | N/A | — | {cs.weight:.0%} |")
    lines.append("")

    # Detailed breakdown
    lines += ["## Detailed Analysis", ""]
    for cs in evaluation.category_scores:
        lines.append(f"### {cs.display_name}")
        if not cs.applicable:
            lines += ["_Not applicable — no relevant activity detected._", ""]
            continue
        lines.append(f"**Score:** {cs.score}/5")
        lines.append("")
        lines.append(cs.justification)
        if cs.positive_evidence:
            lines.append("")
            lines.append("**Strengths:**")
            for ev in cs.positive_evidence[:3]:
                lines.append(f"- {ev}")
        if cs.negative_evidence:
            lines.append("")
            lines.append("**Weaknesses:**")
            for ev in cs.negative_evidence[:3]:
                lines.append(f"- {ev}")
        lines.append("")

    # Improvement suggestions
    if hasattr(evaluation, "_suggestions") and evaluation._suggestions:  # type: ignore[attr-defined]
        lines += ["## Improvement Suggestions", ""]
        for i, suggestion in enumerate(evaluation._suggestions, 1):  # type: ignore[attr-defined]
            lines.append(f"{i}. {suggestion}")
        lines.append("")

    # Warnings
    if evaluation.warnings:
        lines += ["## Evaluation Notes", ""]
        for w in evaluation.warnings:
            lines.append(f"- _{w}_")
        lines.append("")

    return "\n".join(lines)

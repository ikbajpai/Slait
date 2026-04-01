"""Analyze tool usage patterns for efficiency and appropriateness."""

from __future__ import annotations

from collections import Counter

from slait.models.analysis import Pattern, PatternType
from slait.models.transcript import StructuredTranscript

name = "tool_usage"
categories = ["tool_usage"]


def detect(transcript: StructuredTranscript) -> list[Pattern]:
    patterns: list[Pattern] = []
    turns_with_tools = [t for t in transcript.turns if t.has_tools]

    if not turns_with_tools:
        return patterns  # N/A — no tools used

    all_tool_calls = [tc for t in turns_with_tools for tc in t.tool_calls]
    tool_name_counts = Counter(tc.tool_name for tc in all_tool_calls)

    # Check for redundant tool calls (same tool called many times)
    redundant = {name: count for name, count in tool_name_counts.items() if count > 3}

    if not redundant:
        patterns.append(Pattern(
            type=PatternType.tool_appropriate,
            turn_range=(turns_with_tools[0].index, turns_with_tools[-1].index),
            confidence=0.7,
            description=(
                f"{len(all_tool_calls)} tool calls across {len(turns_with_tools)} turns: "
                f"{', '.join(f'{n}×{c}' for n, c in tool_name_counts.most_common(3))}"
            ),
            detector_name=name,
        ))
    else:
        patterns.append(Pattern(
            type=PatternType.tool_redundant,
            turn_range=(turns_with_tools[0].index, turns_with_tools[-1].index),
            confidence=0.75,
            description=(
                f"Redundant tool calls detected: "
                f"{', '.join(f'{n} called {c}x' for n, c in redundant.items())}"
            ),
            detector_name=name,
        ))

    return patterns

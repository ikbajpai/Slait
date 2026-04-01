"""Detect whether a plan was formulated before/during implementation."""

from __future__ import annotations

import re

from slait.models.analysis import Pattern, PatternType
from slait.models.transcript import Speaker, StructuredTranscript

_NUMBERED_LIST_RE = re.compile(r"^\s*\d+[\.\)]\s+\S", re.MULTILINE)
_STEP_PHRASES_RE = re.compile(
    r"\b(step \d|first[,\s]|second[,\s]|third[,\s]|then[,\s]|finally[,\s]|"
    r"plan is|here is my approach|I will:|I'll:|approach:|strategy:|"
    r"let me (start|begin|first)|to (solve|fix|implement) this[,\s])\b",
    re.IGNORECASE,
)

name = "planning"
categories = ["decomposition_planning"]


def detect(transcript: StructuredTranscript) -> list[Pattern]:
    patterns: list[Pattern] = []
    assistant_turns = [t for t in transcript.turns if t.speaker == Speaker.assistant]

    if not assistant_turns:
        return patterns

    plan_found = False
    for turn in assistant_turns[:5]:  # Look in first 5 assistant turns
        content = turn.content

        numbered = _NUMBERED_LIST_RE.findall(content)
        if len(numbered) >= 2:
            patterns.append(Pattern(
                type=PatternType.plan_stated,
                turn_range=(turn.index, turn.index),
                confidence=0.85,
                description=f"Numbered plan with {len(numbered)} steps at turn {turn.index}",
                detector_name=name,
            ))
            plan_found = True
            break

        if _STEP_PHRASES_RE.search(content):
            patterns.append(Pattern(
                type=PatternType.plan_stated,
                turn_range=(turn.index, turn.index),
                confidence=0.7,
                description=f"Planning language detected at turn {turn.index}",
                detector_name=name,
            ))
            plan_found = True
            break

    if not plan_found and len(assistant_turns) > 2:
        patterns.append(Pattern(
            type=PatternType.no_plan,
            turn_range=(assistant_turns[0].index, assistant_turns[min(4, len(assistant_turns)-1)].index),
            confidence=0.65,
            description="No explicit plan detected in first 5 assistant turns",
            detector_name=name,
        ))

    return patterns

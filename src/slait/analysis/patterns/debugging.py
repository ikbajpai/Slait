"""Detect debugging loops and their quality."""

from __future__ import annotations

import re

from slait.models.analysis import Pattern, PatternType
from slait.models.transcript import Speaker, StructuredTranscript

_FIX_INTENT_RE = re.compile(
    r"\b(fix(ed|ing)?|resolv|debug|the issue|the problem|the error|the bug|"
    r"let me try|try(ing)? again|attempt|should work now|this should)\b",
    re.IGNORECASE,
)
_VERIFY_RE = re.compile(
    r"\b(test(ed|ing)?|verif|confirm|check(ed|ing)?|now it|works now|"
    r"let'?s? run|let me run|result should)\b",
    re.IGNORECASE,
)

name = "debugging"
categories = ["debugging_approach", "iteration_quality"]


def detect(transcript: StructuredTranscript) -> list[Pattern]:
    patterns: list[Pattern] = []
    turns_with_errors = transcript.turns_with_errors()

    if not turns_with_errors:
        return patterns

    # Count how many times errors appear
    patterns.append(Pattern(
        type=PatternType.error_encountered,
        turn_range=(turns_with_errors[0].index, turns_with_errors[-1].index),
        confidence=0.9,
        description=f"Errors encountered in {len(turns_with_errors)} turns",
        detector_name=name,
    ))

    # Detect debugging loop: error turns followed by fix attempts
    assistant_turns = [t for t in transcript.turns if t.speaker == Speaker.assistant]
    fix_count = sum(1 for t in assistant_turns if _FIX_INTENT_RE.search(t.content))
    verify_count = sum(1 for t in assistant_turns if _VERIFY_RE.search(t.content))

    if len(turns_with_errors) > 1 and fix_count > 0:
        patterns.append(Pattern(
            type=PatternType.debugging_loop,
            turn_range=(turns_with_errors[0].index, turns_with_errors[-1].index),
            confidence=0.8,
            description=(
                f"Debugging loop: {len(turns_with_errors)} error turns, "
                f"{fix_count} fix attempts, {verify_count} verification attempts"
            ),
            detector_name=name,
        ))

    return patterns

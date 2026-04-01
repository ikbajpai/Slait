"""Detect when the user corrects or redirects the AI."""

from __future__ import annotations

import re

from slait.models.analysis import Pattern, PatternType
from slait.models.transcript import Speaker, StructuredTranscript

_CORRECTION_RE = re.compile(
    r"\b(no[,\.\s]|that'?s? (wrong|not right|incorrect|not what)|"
    r"not what I (meant|asked|wanted|said)|that doesn'?t|"
    r"actually[,\s]|wait[,\s]|hold on|you misunderstood|"
    r"I said|I meant|I asked for|that'?s? not)\b",
    re.IGNORECASE,
)

name = "correction"
categories = ["problem_understanding", "iteration_quality"]


def detect(transcript: StructuredTranscript) -> list[Pattern]:
    patterns: list[Pattern] = []
    user_turns = [t for t in transcript.turns if t.speaker == Speaker.user]

    for turn in user_turns[1:]:  # Skip first user turn (the initial request)
        if _CORRECTION_RE.search(turn.content):
            patterns.append(Pattern(
                type=PatternType.correction_made,
                turn_range=(turn.index, turn.index),
                confidence=0.75,
                description=f"User correction detected at turn {turn.index}",
                detector_name=name,
            ))

    return patterns

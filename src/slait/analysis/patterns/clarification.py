"""Detect whether the session began with clarifying questions."""

from __future__ import annotations

import re

from slait.models.analysis import Pattern, PatternType
from slait.models.transcript import Speaker, StructuredTranscript

_QUESTION_RE = re.compile(r"\?")
_CLARIFICATION_PHRASES = re.compile(
    r"\b(clarif|what do you mean|could you explain|can you elaborate|"
    r"what exactly|scope|requirement|constraint|edge case|what is the expected|"
    r"before I|let me understand|to confirm|just to make sure)\b",
    re.IGNORECASE,
)
_RESTATE_RE = re.compile(
    r"\b(so you want|you('re| are) (asking|looking)|the goal is|"
    r"if I understand|to summarize|in other words|you need)\b",
    re.IGNORECASE,
)

name = "clarification"
categories = ["problem_understanding"]


def detect(transcript: StructuredTranscript) -> list[Pattern]:
    patterns: list[Pattern] = []
    assistant_turns = [t for t in transcript.turns if t.speaker == Speaker.assistant]

    if not assistant_turns:
        return patterns

    # Examine first 3 assistant turns for clarification behavior
    early_turns = assistant_turns[:3]
    early_range = (early_turns[0].index, early_turns[-1].index)

    for turn in early_turns:
        content = turn.content

        if _CLARIFICATION_PHRASES.search(content):
            patterns.append(Pattern(
                type=PatternType.clarification_asked,
                turn_range=(turn.index, turn.index),
                confidence=0.8,
                description=f"Clarifying question or phrase detected at turn {turn.index}",
                detector_name=name,
            ))
            break

        if _RESTATE_RE.search(content):
            patterns.append(Pattern(
                type=PatternType.clarification_asked,
                turn_range=(turn.index, turn.index),
                confidence=0.75,
                description=f"Problem restatement detected at turn {turn.index}",
                detector_name=name,
            ))
            break

        questions = _QUESTION_RE.findall(content)
        if len(questions) >= 2:
            patterns.append(Pattern(
                type=PatternType.clarification_asked,
                turn_range=(turn.index, turn.index),
                confidence=0.6,
                description=f"Multiple questions in early turn {turn.index} suggest clarification",
                detector_name=name,
            ))
            break

    if not patterns:
        patterns.append(Pattern(
            type=PatternType.no_clarification,
            turn_range=early_range,
            confidence=0.7,
            description="No clarifying questions detected in first 3 assistant turns",
            detector_name=name,
        ))

    return patterns

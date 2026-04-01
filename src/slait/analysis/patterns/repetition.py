"""Detect repeated errors — same error occurring without approach change."""

from __future__ import annotations

from slait.models.analysis import Pattern, PatternType
from slait.models.transcript import StructuredTranscript

_SIMILARITY_THRESHOLD = 0.7  # Fraction of tokens shared to count as "same" error

name = "repetition"
categories = ["iteration_quality", "debugging_approach"]


def detect(transcript: StructuredTranscript) -> list[Pattern]:
    patterns: list[Pattern] = []
    error_turns = transcript.turns_with_errors()

    if len(error_turns) < 2:
        return patterns

    # Collect all error strings
    all_errors: list[tuple[int, str]] = []
    for turn in error_turns:
        for err in turn.error_blocks:
            all_errors.append((turn.index, err))

    repeated: list[tuple[int, int, str]] = []
    seen: set[int] = set()

    for i, (ti, ei) in enumerate(all_errors):
        if i in seen:
            continue
        for j, (tj, ej) in enumerate(all_errors[i + 1:], i + 1):
            if j in seen:
                continue
            if _similar(ei, ej):
                repeated.append((ti, tj, ei[:100]))
                seen.add(i)
                seen.add(j)

    for start_idx, end_idx, snippet in repeated:
        patterns.append(Pattern(
            type=PatternType.repeated_error,
            turn_range=(start_idx, end_idx),
            confidence=0.85,
            description=f"Repeated error between turns {start_idx} and {end_idx}: '{snippet}...'",
            detector_name=name,
        ))

    return patterns


def _similar(a: str, b: str) -> bool:
    """Simple token-overlap similarity."""
    tokens_a = set(a.lower().split())
    tokens_b = set(b.lower().split())
    if not tokens_a or not tokens_b:
        return False
    overlap = len(tokens_a & tokens_b)
    return overlap / max(len(tokens_a), len(tokens_b)) >= _SIMILARITY_THRESHOLD

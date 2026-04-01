"""Unit tests for analysis pattern detectors."""

import pytest

from slait.analysis.patterns import clarification, correction, debugging, planning, repetition
from slait.models.analysis import PatternType, SignalPolarity
from slait.models.transcript import (
    SessionMetadata,
    Speaker,
    StructuredTranscript,
    Turn,
)


def make_transcript(*turn_texts: tuple[Speaker, str]) -> StructuredTranscript:
    turns = [
        Turn(index=i, speaker=speaker, content=text)
        for i, (speaker, text) in enumerate(turn_texts)
    ]
    meta = SessionMetadata(
        total_turns=len(turns),
        user_turns=sum(1 for t in turns if t.speaker == Speaker.user),
        assistant_turns=sum(1 for t in turns if t.speaker == Speaker.assistant),
        total_tool_calls=0,
        total_code_blocks=0,
        has_timestamps=False,
    )
    return StructuredTranscript(turns=turns, session_metadata=meta, source_path="test")


class TestClarificationDetector:
    def test_detects_clarifying_question(self):
        t = make_transcript(
            (Speaker.user, "Fix my code"),
            (Speaker.assistant, "Before I start, could you clarify what the expected behavior is?"),
        )
        patterns = clarification.detect(t)
        types = [p.type for p in patterns]
        assert PatternType.clarification_asked in types

    def test_detects_no_clarification(self):
        t = make_transcript(
            (Speaker.user, "Fix my code"),
            (Speaker.assistant, "Here is the fixed code: ```python\npass\n```"),
        )
        patterns = clarification.detect(t)
        types = [p.type for p in patterns]
        assert PatternType.no_clarification in types

    def test_detects_restatement(self):
        t = make_transcript(
            (Speaker.user, "Make it faster"),
            (Speaker.assistant, "So you want me to optimize the performance of the algorithm?"),
        )
        patterns = clarification.detect(t)
        types = [p.type for p in patterns]
        assert PatternType.clarification_asked in types


class TestPlanningDetector:
    def test_detects_numbered_plan(self):
        t = make_transcript(
            (Speaker.user, "Implement auth"),
            (Speaker.assistant, "Here is my plan:\n1. Create user model\n2. Add login endpoint\n3. Add JWT"),
        )
        patterns = planning.detect(t)
        assert any(p.type == PatternType.plan_stated for p in patterns)

    def test_detects_no_plan(self):
        t = make_transcript(
            (Speaker.user, "Implement auth"),
            (Speaker.assistant, "Here's the code:"),
            (Speaker.user, "ok"),
            (Speaker.assistant, "done"),
            (Speaker.user, "more"),
            (Speaker.assistant, "more code"),
        )
        patterns = planning.detect(t)
        assert any(p.type == PatternType.no_plan for p in patterns)


class TestCorrectionDetector:
    def test_detects_explicit_correction(self):
        t = make_transcript(
            (Speaker.user, "Sort the list"),
            (Speaker.assistant, "Here's how to sort..."),
            (Speaker.user, "No, that's wrong, I meant sort descending"),
        )
        patterns = correction.detect(t)
        assert any(p.type == PatternType.correction_made for p in patterns)

    def test_no_correction_in_normal_flow(self):
        t = make_transcript(
            (Speaker.user, "How do I use Python?"),
            (Speaker.assistant, "Python is great for..."),
            (Speaker.user, "Thanks!"),
        )
        patterns = correction.detect(t)
        assert not any(p.type == PatternType.correction_made for p in patterns)


class TestRepetitionDetector:
    def test_detects_repeated_errors(self):
        from slait.models.transcript import Turn as T
        turns = [
            T(index=0, speaker=Speaker.user, content="fix it"),
            T(index=1, speaker=Speaker.assistant, content="trying..."),
            T(index=2, speaker=Speaker.user, content="still broken",
              error_blocks=["TypeError: 'NoneType' has no attribute 'foo'"]),
            T(index=3, speaker=Speaker.assistant, content="let me try again"),
            T(index=4, speaker=Speaker.user, content="same error",
              error_blocks=["TypeError: 'NoneType' has no attribute 'foo'"]),
        ]
        meta = SessionMetadata(5, 3, 2, 0, 0, False)
        t = StructuredTranscript(turns=turns, session_metadata=meta, source_path="test")
        patterns = repetition.detect(t)
        assert any(p.type == PatternType.repeated_error for p in patterns)

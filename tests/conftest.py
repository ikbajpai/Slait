"""Shared pytest fixtures."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from slait.config.schema import AppConfig, LLMConfig, OutputConfig
from slait.llm.adapters.mock import MockAdapter
from slait.models.transcript import (
    CodeBlock,
    CodeContext,
    RawTranscript,
    SessionMetadata,
    Speaker,
    StructuredTranscript,
    TranscriptFormat,
    Turn,
)

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def mock_llm_client():
    """Mock LLM client with default responses."""
    responses_path = FIXTURES_DIR / "llm_responses" / "default_responses.json"
    return MockAdapter(responses_path if responses_path.exists() else None)


@pytest.fixture
def default_config():
    """Default AppConfig with no LLM (rule-based only for tests)."""
    return AppConfig(
        llm=LLMConfig(provider="none"),
        output=OutputConfig(format="json", include_suggestions=True),
        rubric="default",
        log_level="warning",
    )


@pytest.fixture
def minimal_transcript():
    """A minimal 2-turn structured transcript."""
    turns = [
        Turn(
            index=0,
            speaker=Speaker.user,
            content="Fix the bug where the login form doesn't validate email.",
        ),
        Turn(
            index=1,
            speaker=Speaker.assistant,
            content=(
                "I'll fix the email validation. First, let me understand the issue.\n"
                "The problem is in the validateEmail function — it's missing a regex check.\n\n"
                "```python\ndef validate_email(email: str) -> bool:\n"
                "    import re\n"
                "    return bool(re.match(r'^[^@]+@[^@]+\\.[^@]+$', email))\n```"
            ),
            code_blocks=[
                CodeBlock(
                    language="python",
                    content="def validate_email(email: str) -> bool:\n    import re\n    return bool(re.match(r'^[^@]+@[^@]+\\.[^@]+$', email))",
                    context=CodeContext.written,
                )
            ],
        ),
    ]
    metadata = SessionMetadata(
        total_turns=2,
        user_turns=1,
        assistant_turns=1,
        total_tool_calls=0,
        total_code_blocks=1,
        has_timestamps=False,
    )
    return StructuredTranscript(turns=turns, session_metadata=metadata, source_path="test.json")


@pytest.fixture
def simple_raw_transcript():
    """A simple JSON-format raw transcript."""
    content = json.dumps({
        "messages": [
            {"role": "user", "content": "How do I reverse a string in Python?"},
            {"role": "assistant", "content": "You can reverse a string using slicing: `s[::-1]`. For example: `'hello'[::-1]` gives `'olleh'`."},
            {"role": "user", "content": "What about reversing a list?"},
            {"role": "assistant", "content": "For a list, use `my_list.reverse()` (in-place) or `reversed(my_list)` (returns iterator). Or slicing: `my_list[::-1]` returns a new reversed list."},
        ]
    })
    return RawTranscript(
        source_path="test.json",
        format_detected=TranscriptFormat.json,
        raw_content=content,
        metadata={},
        validation_warnings=[],
    )

"""Main parsing orchestrator — RawTranscript → StructuredTranscript."""

from __future__ import annotations

import logging

from slait.models.transcript import (
    RawTranscript,
    SessionMetadata,
    Speaker,
    StructuredTranscript,
    Turn,
)
from slait.parsing.code_extractor import extract_code_blocks
from slait.parsing.error_extractor import extract_errors, extract_file_references
from slait.parsing.tool_extractor import extract_tool_calls
from slait.parsing.turn_splitter import split_turns

logger = logging.getLogger(__name__)


def parse(raw: RawTranscript) -> StructuredTranscript:
    """Transform RawTranscript into StructuredTranscript. Always succeeds."""
    turn_pairs = split_turns(raw.raw_content, raw.format_detected)

    if not turn_pairs:
        logger.warning("No turns found in %s; producing empty transcript", raw.source_path)

    turns: list[Turn] = []
    for idx, (speaker, content) in enumerate(turn_pairs):
        is_assistant = speaker == Speaker.assistant
        turn = Turn(
            index=idx,
            speaker=speaker,
            content=content,
            tool_calls=extract_tool_calls(content),
            code_blocks=extract_code_blocks(content, is_assistant=is_assistant),
            error_blocks=extract_errors(content),
            file_references=extract_file_references(content),
            timestamp=None,  # Timestamp parsing skipped for v1
        )
        turns.append(turn)

    metadata = _compute_metadata(turns)
    logger.debug(
        "Parsed %s: %d turns (%d user, %d assistant), %d code blocks, %d tool calls",
        raw.source_path,
        metadata.total_turns,
        metadata.user_turns,
        metadata.assistant_turns,
        metadata.total_code_blocks,
        metadata.total_tool_calls,
    )

    return StructuredTranscript(
        turns=turns,
        session_metadata=metadata,
        source_path=raw.source_path,
    )


def _compute_metadata(turns: list[Turn]) -> SessionMetadata:
    user_turns = sum(1 for t in turns if t.speaker == Speaker.user)
    assistant_turns = sum(1 for t in turns if t.speaker == Speaker.assistant)
    total_tool_calls = sum(len(t.tool_calls) for t in turns)
    total_code_blocks = sum(len(t.code_blocks) for t in turns)

    return SessionMetadata(
        total_turns=len(turns),
        user_turns=user_turns,
        assistant_turns=assistant_turns,
        total_tool_calls=total_tool_calls,
        total_code_blocks=total_code_blocks,
        has_timestamps=any(t.timestamp is not None for t in turns),
    )

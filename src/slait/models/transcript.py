"""Transcript data models — from raw file content to structured turns."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class TranscriptFormat(str, Enum):
    json = "json"
    markdown = "markdown"
    plaintext = "plaintext"
    unknown = "unknown"


class Speaker(str, Enum):
    user = "user"
    assistant = "assistant"
    system = "system"


class CodeContext(str, Enum):
    written = "written"       # New code produced in this turn
    discussed = "discussed"   # Code referenced but not newly written
    error_output = "error_output"
    example = "example"


@dataclass
class ToolCall:
    tool_name: str
    input_summary: str
    output_summary: str
    success: bool | None = None


@dataclass
class CodeBlock:
    language: str | None
    content: str
    context: CodeContext = CodeContext.written


@dataclass
class Turn:
    index: int
    speaker: Speaker
    content: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    code_blocks: list[CodeBlock] = field(default_factory=list)
    error_blocks: list[str] = field(default_factory=list)
    file_references: list[str] = field(default_factory=list)
    timestamp: datetime | None = None

    @property
    def has_tools(self) -> bool:
        return len(self.tool_calls) > 0

    @property
    def has_code(self) -> bool:
        return len(self.code_blocks) > 0

    @property
    def has_errors(self) -> bool:
        return len(self.error_blocks) > 0

    @property
    def word_count(self) -> int:
        return len(self.content.split())


@dataclass
class SessionMetadata:
    total_turns: int
    user_turns: int
    assistant_turns: int
    total_tool_calls: int
    total_code_blocks: int
    has_timestamps: bool
    estimated_duration_seconds: float | None = None


@dataclass
class RawTranscript:
    source_path: str
    format_detected: TranscriptFormat
    raw_content: str
    metadata: dict = field(default_factory=dict)
    validation_warnings: list[str] = field(default_factory=list)


@dataclass
class StructuredTranscript:
    turns: list[Turn]
    session_metadata: SessionMetadata
    source_path: str

    def user_turns(self) -> list[Turn]:
        return [t for t in self.turns if t.speaker == Speaker.user]

    def assistant_turns(self) -> list[Turn]:
        return [t for t in self.turns if t.speaker == Speaker.assistant]

    def turns_with_errors(self) -> list[Turn]:
        return [t for t in self.turns if t.has_errors]

    def turns_with_code(self) -> list[Turn]:
        return [t for t in self.turns if t.has_code]

    def excerpt(self, start: int, end: int) -> str:
        """Return a formatted excerpt of turns [start, end] (inclusive)."""
        selected = [t for t in self.turns if start <= t.index <= end]
        lines = []
        for turn in selected:
            speaker_label = "User" if turn.speaker == Speaker.user else "Assistant"
            lines.append(f"[Turn {turn.index}] {speaker_label}: {turn.content}")
        return "\n\n".join(lines)

    def full_text(self) -> str:
        return self.excerpt(0, len(self.turns) - 1)

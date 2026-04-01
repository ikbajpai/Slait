"""Plain text transcript handler — lowest priority fallback.

Handles transcripts with simple prefix markers:
  User: ...
  Human: ...
  Assistant: ...
  AI: ...
"""

from __future__ import annotations

import re
from pathlib import Path

from slait.models.transcript import RawTranscript, TranscriptFormat

_PREFIX_PATTERN = re.compile(
    r"^(user|human|assistant|ai|claude)\s*:",
    re.IGNORECASE | re.MULTILINE,
)


class PlaintextHandler:
    name = "plaintext"
    priority = 10  # Fallback — always claims it can handle

    def can_handle(self, path: Path, content: str) -> bool:
        return bool(content.strip())  # Accept any non-empty file as fallback

    def parse(self, content: str, source_path: str) -> RawTranscript:
        warnings: list[str] = []

        if not _PREFIX_PATTERN.search(content):
            warnings.append(
                "No speaker prefixes detected (e.g. 'User:', 'Assistant:'). "
                "Turn splitting will be best-effort."
            )

        return RawTranscript(
            source_path=source_path,
            format_detected=TranscriptFormat.plaintext,
            raw_content=content,
            metadata={},
            validation_warnings=warnings,
        )

"""Markdown transcript format handler.

Supports transcripts with speaker headers like:
  ## User
  ...content...

  ## Assistant
  ...content...

Or bold markers like:
  **User:** ...
  **Assistant:** ...
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

from slait.models.transcript import RawTranscript, TranscriptFormat

logger = logging.getLogger(__name__)

_HEADER_PATTERN = re.compile(
    r"^#{1,3}\s*(user|human|assistant|ai|claude|chatgpt)\s*$",
    re.IGNORECASE | re.MULTILINE,
)
_BOLD_PATTERN = re.compile(
    r"^\*\*(user|human|assistant|ai|claude|chatgpt)\*\*\s*:?",
    re.IGNORECASE | re.MULTILINE,
)


class MarkdownHandler:
    name = "markdown"
    priority = 70

    def can_handle(self, path: Path, content: str) -> bool:
        if path.suffix.lower() in (".md", ".markdown"):
            return True
        # Heuristic: has recognizable speaker headers
        return bool(_HEADER_PATTERN.search(content) or _BOLD_PATTERN.search(content))

    def parse(self, content: str, source_path: str) -> RawTranscript:
        warnings: list[str] = []

        if not _HEADER_PATTERN.search(content) and not _BOLD_PATTERN.search(content):
            warnings.append("No speaker markers detected in Markdown; may parse incorrectly")

        return RawTranscript(
            source_path=source_path,
            format_detected=TranscriptFormat.markdown,
            raw_content=content,
            metadata={},
            validation_warnings=warnings,
        )

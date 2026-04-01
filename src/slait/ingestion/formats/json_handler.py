"""JSON transcript format handler.

Supports:
- Claude.ai export format (messages array)
- OpenAI ChatGPT export format (mapping with messages)
- Generic format: {"messages": [{"role": "user"|"assistant", "content": "..."}]}
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from slait.models.transcript import RawTranscript, TranscriptFormat

logger = logging.getLogger(__name__)


class JsonHandler:
    name = "json"
    priority = 90

    def can_handle(self, path: Path, content: str) -> bool:
        if path.suffix.lower() == ".json":
            try:
                json.loads(content)
                return True
            except json.JSONDecodeError:
                return False
        # Try content heuristic even without .json extension
        stripped = content.strip()
        if stripped.startswith("{") or stripped.startswith("["):
            try:
                json.loads(content)
                return True
            except json.JSONDecodeError:
                pass
        return False

    def parse(self, content: str, source_path: str) -> RawTranscript:
        data = json.loads(content)
        metadata: dict = {}
        warnings: list[str] = []

        # Normalize different JSON schemas into a consistent structure
        if isinstance(data, list):
            # Plain array of message objects
            messages = data
        elif isinstance(data, dict):
            # Try known keys
            messages = (
                data.get("messages")
                or data.get("conversation")
                or data.get("turns")
                or []
            )
            metadata = {k: v for k, v in data.items() if k not in ("messages", "conversation", "turns")}
        else:
            raise ValueError("JSON transcript must be an array or object")

        if not messages:
            warnings.append("No messages array found in JSON; transcript may be empty")

        return RawTranscript(
            source_path=source_path,
            format_detected=TranscriptFormat.json,
            raw_content=content,
            metadata=metadata,
            validation_warnings=warnings,
        )

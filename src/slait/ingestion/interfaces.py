"""FormatHandler protocol definition."""

from pathlib import Path
from typing import Protocol

from slait.models.transcript import RawTranscript


class FormatHandler(Protocol):
    name: str
    priority: int  # Higher = tried first (0–100)

    def can_handle(self, path: Path, content: str) -> bool:
        """Return True if this handler can parse the given content."""
        ...

    def parse(self, content: str, source_path: str) -> RawTranscript:
        """Parse content into a RawTranscript. Raises ValueError on parse failure."""
        ...

"""PatternDetector protocol."""

from typing import Protocol

from slait.models.analysis import Pattern
from slait.models.transcript import StructuredTranscript


class PatternDetector(Protocol):
    name: str
    categories: list[str]  # Which evaluation categories this detector informs

    def detect(self, transcript: StructuredTranscript) -> list[Pattern]:
        """Detect patterns in transcript. Returns empty list if none found."""
        ...

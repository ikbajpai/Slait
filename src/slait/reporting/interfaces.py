"""ReportFormatter protocol."""

from typing import Protocol

from slait.models.evaluation import EvaluationResult
from slait.models.transcript import StructuredTranscript


class ReportFormatter(Protocol):
    name: str
    file_extension: str

    def format(self, evaluation: EvaluationResult, transcript: StructuredTranscript) -> str:
        """Render the evaluation as a formatted string."""
        ...

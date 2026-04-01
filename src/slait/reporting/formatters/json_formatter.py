"""JSON output formatter."""

from __future__ import annotations

import json
from dataclasses import asdict

from slait.models.evaluation import EvaluationResult
from slait.models.transcript import StructuredTranscript

name = "json"
file_extension = ".json"


def format(evaluation: EvaluationResult, transcript: StructuredTranscript) -> str:  # noqa: A001
    data = {
        "source": evaluation.source_path,
        "overall": {
            "score": evaluation.overall_score,
            "label": evaluation.overall_label.value,
            "confidence": evaluation.confidence.value,
        },
        "summary": evaluation.qualitative_summary,
        "categories": [
            {
                "name": cs.name,
                "display_name": cs.display_name,
                "score": cs.score,
                "weight": cs.weight,
                "applicable": cs.applicable,
                "justification": cs.justification,
                "positive_evidence": cs.positive_evidence,
                "negative_evidence": cs.negative_evidence,
            }
            for cs in evaluation.category_scores
        ],
        "session_metadata": {
            "total_turns": transcript.session_metadata.total_turns,
            "user_turns": transcript.session_metadata.user_turns,
            "assistant_turns": transcript.session_metadata.assistant_turns,
            "total_tool_calls": transcript.session_metadata.total_tool_calls,
            "total_code_blocks": transcript.session_metadata.total_code_blocks,
        },
        "warnings": evaluation.warnings,
    }
    return json.dumps(data, indent=2)

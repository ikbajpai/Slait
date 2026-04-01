"""Main reporting orchestrator — select formatter, generate suggestions, produce output."""

from __future__ import annotations

import logging
from pathlib import Path

from slait.config.schema import AppConfig
from slait.models.evaluation import EvaluationResult
from slait.models.transcript import StructuredTranscript
from slait.reporting.formatters import json_formatter, markdown_formatter, terminal_formatter
from slait.reporting.suggestion_generator import generate_suggestions

logger = logging.getLogger(__name__)

_FORMATTERS = {
    "json": json_formatter,
    "markdown": markdown_formatter,
    "md": markdown_formatter,
    "terminal": terminal_formatter,
}


def report(
    evaluation: EvaluationResult,
    transcript: StructuredTranscript,
    config: AppConfig,
    output_path: Path | None = None,
) -> str:
    """Render evaluation to string (and optionally write to file)."""
    fmt_name = config.output.format.lower()
    formatter = _FORMATTERS.get(fmt_name, terminal_formatter)

    if formatter is None:
        logger.warning("Unknown format '%s'; using terminal", fmt_name)
        formatter = terminal_formatter

    # Attach suggestions to evaluation (avoids threading suggestions through signatures)
    if config.output.include_suggestions:
        suggestions = generate_suggestions(evaluation, config.output.max_suggestions)
        evaluation._suggestions = suggestions  # type: ignore[attr-defined]
    else:
        evaluation._suggestions = []  # type: ignore[attr-defined]

    rendered = formatter.format(evaluation, transcript)  # type: ignore[attr-defined]

    if output_path:
        output_path.write_text(rendered, encoding="utf-8")
        logger.info("Report written to %s", output_path)

    return rendered

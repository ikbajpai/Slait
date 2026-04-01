"""Pipeline runner — sequential execution of all 5 stages.

This is the only module that imports from multiple stage modules.
"""

from __future__ import annotations

import logging
import time
from pathlib import Path

from slait.analysis.analyzer import analyze
from slait.config.schema import AppConfig
from slait.evaluation.evaluator import evaluate
from slait.evaluation.rubric_loader import load_rubric
from slait.ingestion.ingestor import ingest
from slait.llm.client import create_client
from slait.models.analysis import AnalysisResult
from slait.models.evaluation import EvaluationResult
from slait.models.transcript import StructuredTranscript
from slait.parsing.parser import parse
from slait.reporting.reporter import report

logger = logging.getLogger(__name__)


class PipelineError(Exception):
    """Raised when a pipeline stage fails unrecoverably."""


def run(
    config: AppConfig,
    input_path: Path,
    output_path: Path | None = None,
) -> str:
    """Execute the full SLAIT pipeline. Returns the formatted report string."""
    t_start = time.monotonic()
    logger.info("Pipeline starting: %s", input_path)

    # Stage 1: Ingest
    raw = _run_stage("Ingestion", lambda: ingest(input_path))

    # Stage 2: Parse
    transcript: StructuredTranscript = _run_stage("Parsing", lambda: parse(raw))

    # Stage 3: Analyze (load rubric first to get categories)
    rubric = _run_stage("RubricLoad", lambda: load_rubric(config.rubric))
    categories = rubric["categories"]
    llm_client = create_client(config)
    analysis: AnalysisResult = _run_stage(
        "Analysis", lambda: analyze(transcript, categories, llm_client)
    )

    # Stage 4: Evaluate
    evaluation: EvaluationResult = _run_stage(
        "Evaluation", lambda: evaluate(analysis, config, str(input_path))
    )

    # Stage 5: Report
    rendered: str = _run_stage(
        "Reporting", lambda: report(evaluation, transcript, config, output_path)
    )

    elapsed = time.monotonic() - t_start
    logger.info("Pipeline complete in %.1fs", elapsed)

    return rendered


def _run_stage(name: str, fn):
    """Execute a pipeline stage, wrapping errors with context."""
    t0 = time.monotonic()
    try:
        result = fn()
        logger.debug("Stage '%s' completed in %.2fs", name, time.monotonic() - t0)
        return result
    except PipelineError:
        raise  # Already wrapped
    except Exception as exc:
        raise PipelineError(f"Stage '{name}' failed: {exc}") from exc

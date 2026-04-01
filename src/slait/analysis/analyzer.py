"""Main analysis orchestrator — run all detectors, aggregate results."""

from __future__ import annotations

import logging
from typing import Any

from slait.analysis.llm_analysis.category_analyzer import analyze_categories
from slait.analysis.patterns import (
    clarification,
    correction,
    debugging,
    planning,
    repetition,
    tool_usage,
)
from slait.analysis.signal_aggregator import build_result
from slait.llm.interfaces import LLMClient
from slait.models.analysis import AnalysisResult, Pattern
from slait.models.transcript import StructuredTranscript

logger = logging.getLogger(__name__)

_DETECTORS = [clarification, correction, debugging, planning, repetition, tool_usage]


def analyze(
    transcript: StructuredTranscript,
    categories: list[dict[str, Any]],
    llm_client: LLMClient | None,
) -> AnalysisResult:
    """Extract signals from transcript using rules and optionally LLM."""
    warnings: list[str] = []

    # Stage 1: Rule-based pattern detection
    patterns: list[Pattern] = []
    for detector in _DETECTORS:
        try:
            found = detector.detect(transcript)
            patterns.extend(found)
            logger.debug("Detector '%s': %d patterns", detector.name, len(found))
        except Exception as exc:
            msg = f"Pattern detector '{detector.name}' failed: {exc}"
            logger.warning(msg)
            warnings.append(msg)

    logger.info("Rule-based: %d patterns found", len(patterns))

    # Stage 2: LLM-based analysis (if available)
    llm_assessments = []
    llm_available = llm_client is not None

    if llm_client is not None:
        logger.info("Running LLM analysis for %d categories", len(categories))
        try:
            llm_assessments = analyze_categories(transcript, categories, llm_client)
            logger.info("LLM analysis: %d assessments returned", len(llm_assessments))
        except Exception as exc:
            msg = f"LLM analysis failed: {exc}"
            logger.warning(msg)
            warnings.append(msg)
            llm_available = False
    else:
        warnings.append("LLM unavailable; running rule-based analysis only (lower confidence)")

    category_names = [c["name"] for c in categories]
    return build_result(patterns, llm_assessments, category_names, llm_available, warnings)

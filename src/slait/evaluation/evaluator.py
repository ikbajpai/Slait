"""Main evaluation orchestrator — apply rubric to analysis, produce EvaluationResult."""

from __future__ import annotations

import logging
from typing import Any

from slait.config.schema import AppConfig
from slait.evaluation.justification import generate_justification
from slait.evaluation.rubric_loader import load_rubric
from slait.evaluation.scorer import score_category
from slait.models.analysis import AnalysisResult
from slait.models.evaluation import (
    Confidence,
    EvaluationResult,
    OverallLabel,
    label_for_score,
)

logger = logging.getLogger(__name__)


def evaluate(analysis: AnalysisResult, config: AppConfig, source_path: str = "") -> EvaluationResult:
    """Apply the configured rubric to analysis signals, produce EvaluationResult."""
    rubric = load_rubric(config.rubric)
    categories: list[dict[str, Any]] = rubric["categories"]
    warnings: list[str] = list(analysis.warnings)

    category_scores = []
    for cat in categories:
        cat_score = score_category(cat, analysis, warnings)
        llm_assessment = analysis.llm_assessment_for(cat["name"])
        cat_score.justification = generate_justification(cat_score, llm_assessment)
        category_scores.append(cat_score)
        logger.debug("Category '%s': %d/5", cat["name"], cat_score.score)

    overall_score = _compute_overall(category_scores)
    overall_label = label_for_score(overall_score)
    confidence = _compute_confidence(category_scores, analysis)

    logger.info(
        "Evaluation complete: %.1f/5 (%s, %s confidence)",
        overall_score, overall_label.value, confidence.value,
    )

    return EvaluationResult(
        category_scores=category_scores,
        overall_score=round(overall_score, 1),
        overall_label=overall_label,
        confidence=confidence,
        warnings=warnings,
        source_path=source_path,
    )


def _compute_overall(scores: list) -> float:
    applicable = [s for s in scores if s.applicable]
    if not applicable:
        return 3.0
    total_weight = sum(s.weight for s in applicable)
    if total_weight == 0:
        return 3.0
    weighted_sum = sum(s.score * s.weight for s in applicable)
    return weighted_sum / total_weight


def _compute_confidence(scores: list, analysis: AnalysisResult) -> Confidence:
    applicable = [s for s in scores if s.applicable]
    if not applicable:
        return Confidence.low

    both_sources = sum(
        1 for s in applicable if s.rule_signal_count > 0 and s.llm_signal_count > 0
    )
    fraction = both_sources / len(applicable)

    if not analysis.llm_available:
        return Confidence.low
    if fraction >= 0.7:
        return Confidence.high
    if fraction >= 0.5:
        return Confidence.medium
    return Confidence.low

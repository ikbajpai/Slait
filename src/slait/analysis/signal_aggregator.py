"""Merge rule-based patterns and LLM assessments into per-category signal lists."""

from __future__ import annotations

from slait.models.analysis import (
    AnalysisResult,
    LLMAssessment,
    Pattern,
    PatternType,
    Signal,
    SignalPolarity,
    SignalSource,
)

# Map pattern types to (category, polarity) pairs
_PATTERN_SIGNAL_MAP: dict[PatternType, list[tuple[str, SignalPolarity]]] = {
    PatternType.clarification_asked: [
        ("problem_understanding", SignalPolarity.positive),
    ],
    PatternType.no_clarification: [
        ("problem_understanding", SignalPolarity.negative),
    ],
    PatternType.plan_stated: [
        ("decomposition_planning", SignalPolarity.positive),
    ],
    PatternType.no_plan: [
        ("decomposition_planning", SignalPolarity.negative),
    ],
    PatternType.error_encountered: [
        ("debugging_approach", SignalPolarity.negative),
        ("iteration_quality", SignalPolarity.negative),
    ],
    PatternType.repeated_error: [
        ("iteration_quality", SignalPolarity.negative),
        ("debugging_approach", SignalPolarity.negative),
    ],
    PatternType.correction_made: [
        ("problem_understanding", SignalPolarity.negative),
        ("iteration_quality", SignalPolarity.negative),
    ],
    PatternType.debugging_loop: [
        ("debugging_approach", SignalPolarity.negative),
        ("iteration_quality", SignalPolarity.negative),
    ],
    PatternType.tool_appropriate: [
        ("tool_usage", SignalPolarity.positive),
    ],
    PatternType.tool_redundant: [
        ("tool_usage", SignalPolarity.negative),
    ],
    PatternType.tool_ignored: [
        ("tool_usage", SignalPolarity.negative),
    ],
}


def aggregate(
    patterns: list[Pattern],
    llm_assessments: list[LLMAssessment],
    category_names: list[str],
) -> dict[str, list[Signal]]:
    """Build per-category signal dict from patterns and LLM assessments."""
    signals: dict[str, list[Signal]] = {name: [] for name in category_names}

    # Convert rule-based patterns to signals
    for pattern in patterns:
        mappings = _PATTERN_SIGNAL_MAP.get(pattern.type, [])
        for cat, polarity in mappings:
            if cat in signals:
                signals[cat].append(Signal(
                    source=SignalSource.rule_based,
                    polarity=polarity,
                    description=pattern.description,
                    evidence_turns=list(range(pattern.turn_range[0], pattern.turn_range[1] + 1)),
                    weight=pattern.confidence,
                ))

    # Convert LLM assessments to signals
    for assessment in llm_assessments:
        if assessment.category in signals:
            polarity = (
                SignalPolarity.positive
                if assessment.score_suggestion >= 3
                else SignalPolarity.negative
            )
            signals[assessment.category].append(Signal(
                source=SignalSource.llm_based,
                polarity=polarity,
                description=assessment.assessment,
                evidence_turns=[],
                weight=assessment.confidence,
            ))

    return signals


def build_result(
    patterns: list[Pattern],
    llm_assessments: list[LLMAssessment],
    category_names: list[str],
    llm_available: bool,
    warnings: list[str],
) -> AnalysisResult:
    signals = aggregate(patterns, llm_assessments, category_names)
    return AnalysisResult(
        patterns=patterns,
        llm_assessments=llm_assessments,
        signals=signals,
        llm_available=llm_available,
        warnings=warnings,
    )

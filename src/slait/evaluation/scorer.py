"""Score computation for a single rubric category."""

from __future__ import annotations

import logging

from slait.models.analysis import AnalysisResult, Signal, SignalPolarity, SignalSource
from slait.models.evaluation import CategoryScore

logger = logging.getLogger(__name__)

_LLM_WEIGHT = 0.6
_RULE_WEIGHT = 0.4
_DISAGREEMENT_THRESHOLD = 1.5


def score_category(
    category: dict,
    analysis: AnalysisResult,
    warnings: list[str],
) -> CategoryScore:
    """Compute a CategoryScore for one rubric category."""
    cat_name = category["name"]
    signals = analysis.signals_for(cat_name)
    llm_assessment = analysis.llm_assessment_for(cat_name)

    # Separate signals by source
    rule_signals = [s for s in signals if s.source == SignalSource.rule_based]
    llm_signal = next((s for s in signals if s.source == SignalSource.llm_based), None)

    # Check applicability: tool_usage is N/A if no tool signals at all
    if cat_name == "tool_usage" and not rule_signals and not llm_signal:
        return CategoryScore(
            name=cat_name,
            display_name=category["display_name"],
            score=3,
            weight=category["weight"],
            justification="N/A — no tool usage detected in this session.",
            applicable=False,
        )

    llm_score: int | None = llm_assessment.score_suggestion if llm_assessment else None
    rule_score: int | None = _compute_rule_score(rule_signals) if rule_signals else None

    # Apply scoring algorithm from MODULE_INTERFACES.md
    if llm_score is not None and rule_score is not None:
        diff = abs(llm_score - rule_score)
        if diff <= _DISAGREEMENT_THRESHOLD:
            final_score = llm_score
        else:
            final_score = round(_LLM_WEIGHT * llm_score + _RULE_WEIGHT * rule_score)
            warnings.append(
                f"LLM ({llm_score}) and rules ({rule_score}) disagree on '{cat_name}' "
                f"(diff={diff:.1f}); using weighted blend"
            )
    elif llm_score is not None:
        final_score = llm_score
    elif rule_score is not None:
        final_score = rule_score
    else:
        final_score = 3  # Neutral default

    final_score = max(1, min(5, final_score))

    positive_ev = _collect_evidence(signals, SignalPolarity.positive)
    negative_ev = _collect_evidence(signals, SignalPolarity.negative)
    if llm_assessment:
        positive_ev.extend(e for e in llm_assessment.evidence if llm_score and llm_score >= 3)
        negative_ev.extend(e for e in llm_assessment.evidence if llm_score and llm_score < 3)

    return CategoryScore(
        name=cat_name,
        display_name=category["display_name"],
        score=final_score,
        weight=category["weight"],
        justification="",  # Filled by justification.py
        positive_evidence=positive_ev[:5],
        negative_evidence=negative_ev[:5],
        rule_signal_count=len(rule_signals),
        llm_signal_count=1 if llm_signal else 0,
        applicable=True,
    )


def _compute_rule_score(signals: list[Signal]) -> int:
    """Heuristic score from rule-based signals (weighted positive/negative balance)."""
    pos_weight = sum(s.weight for s in signals if s.polarity == SignalPolarity.positive)
    neg_weight = sum(s.weight for s in signals if s.polarity == SignalPolarity.negative)
    total = pos_weight + neg_weight

    if total == 0:
        return 3

    ratio = pos_weight / total  # 0.0 (all negative) to 1.0 (all positive)
    # Map ratio to 1–5 scale
    if ratio >= 0.85:
        return 5
    elif ratio >= 0.65:
        return 4
    elif ratio >= 0.40:
        return 3
    elif ratio >= 0.20:
        return 2
    return 1


def _collect_evidence(signals: list[Signal], polarity: SignalPolarity) -> list[str]:
    return [s.description for s in signals if s.polarity == polarity]

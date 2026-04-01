"""Unit tests for evaluation module."""

import pytest

from slait.evaluation.scorer import _compute_rule_score, score_category
from slait.models.analysis import (
    AnalysisResult,
    LLMAssessment,
    Signal,
    SignalPolarity,
    SignalSource,
)
from slait.models.evaluation import Confidence, OverallLabel, label_for_score


class TestScoreComputation:
    def test_label_for_score_boundaries(self):
        assert label_for_score(1.0) == OverallLabel.poor
        assert label_for_score(1.4) == OverallLabel.poor
        assert label_for_score(1.5) == OverallLabel.below_average
        assert label_for_score(2.5) == OverallLabel.adequate
        assert label_for_score(3.5) == OverallLabel.good
        assert label_for_score(4.5) == OverallLabel.excellent
        assert label_for_score(5.0) == OverallLabel.excellent

    def test_rule_score_all_positive(self):
        signals = [
            Signal(SignalSource.rule_based, SignalPolarity.positive, "good", weight=1.0),
            Signal(SignalSource.rule_based, SignalPolarity.positive, "good", weight=1.0),
        ]
        assert _compute_rule_score(signals) >= 4

    def test_rule_score_all_negative(self):
        signals = [
            Signal(SignalSource.rule_based, SignalPolarity.negative, "bad", weight=1.0),
            Signal(SignalSource.rule_based, SignalPolarity.negative, "bad", weight=1.0),
        ]
        assert _compute_rule_score(signals) <= 2

    def test_rule_score_balanced(self):
        signals = [
            Signal(SignalSource.rule_based, SignalPolarity.positive, "good", weight=1.0),
            Signal(SignalSource.rule_based, SignalPolarity.negative, "bad", weight=1.0),
        ]
        score = _compute_rule_score(signals)
        assert score == 3


class TestCategoryScoring:
    def _make_category(self, name="problem_understanding"):
        return {
            "name": name,
            "display_name": "Problem Understanding",
            "weight": 0.15,
            "description": "Test",
            "evaluation_method": "hybrid",
        }

    def test_tool_usage_na_when_no_signals(self):
        cat = self._make_category("tool_usage")
        analysis = AnalysisResult()
        warnings: list[str] = []
        score = score_category(cat, analysis, warnings)
        assert not score.applicable

    def test_llm_score_used_when_rules_agree(self):
        cat = self._make_category()
        signals = {
            "problem_understanding": [
                Signal(SignalSource.rule_based, SignalPolarity.positive, "good", weight=1.0),
                Signal(SignalSource.llm_based, SignalPolarity.positive, "also good", weight=0.9),
            ]
        }
        assessment = LLMAssessment(
            category="problem_understanding",
            assessment="Good understanding.",
            score_suggestion=4,
            confidence=0.8,
        )
        analysis = AnalysisResult(
            signals=signals,
            llm_assessments=[assessment],
            llm_available=True,
        )
        warnings: list[str] = []
        score = score_category(cat, analysis, warnings)
        assert score.score == 4
        assert score.applicable

    def test_warning_on_llm_rule_disagreement(self):
        cat = self._make_category()
        signals = {
            "problem_understanding": [
                Signal(SignalSource.rule_based, SignalPolarity.negative, "bad", weight=1.0),
                Signal(SignalSource.rule_based, SignalPolarity.negative, "also bad", weight=1.0),
                Signal(SignalSource.llm_based, SignalPolarity.positive, "actually good", weight=0.9),
            ]
        }
        assessment = LLMAssessment(
            category="problem_understanding",
            assessment="Actually quite good.",
            score_suggestion=5,
            confidence=0.8,
        )
        analysis = AnalysisResult(
            signals=signals,
            llm_assessments=[assessment],
            llm_available=True,
        )
        warnings: list[str] = []
        score_category(cat, analysis, warnings)
        # Should have a disagreement warning
        assert any("disagree" in w for w in warnings)

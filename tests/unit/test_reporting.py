"""Unit tests for reporting module."""

import json

import pytest

from slait.models.evaluation import (
    CategoryScore,
    Confidence,
    EvaluationResult,
    OverallLabel,
)
from slait.reporting.formatters import json_formatter, markdown_formatter
from slait.reporting.suggestion_generator import generate_suggestions


def make_evaluation(scores: dict[str, int] | None = None) -> EvaluationResult:
    if scores is None:
        scores = {"problem_understanding": 4, "iteration_quality": 2}

    category_scores = [
        CategoryScore(
            name=name,
            display_name=name.replace("_", " ").title(),
            score=score,
            weight=0.5,
            justification=f"Score {score}/5.",
            applicable=True,
        )
        for name, score in scores.items()
    ]
    return EvaluationResult(
        category_scores=category_scores,
        overall_score=sum(scores.values()) / len(scores),
        overall_label=OverallLabel.adequate,
        confidence=Confidence.medium,
        source_path="test.json",
    )


class TestJsonFormatter:
    def test_produces_valid_json(self, minimal_transcript):
        ev = make_evaluation()
        output = json_formatter.format(ev, minimal_transcript)
        data = json.loads(output)
        assert "overall" in data
        assert "categories" in data

    def test_includes_score(self, minimal_transcript):
        ev = make_evaluation({"problem_understanding": 4})
        output = json_formatter.format(ev, minimal_transcript)
        data = json.loads(output)
        assert data["overall"]["score"] == 4.0


class TestMarkdownFormatter:
    def test_produces_markdown_headers(self, minimal_transcript):
        ev = make_evaluation()
        output = markdown_formatter.format(ev, minimal_transcript)
        assert "# SLAIT Evaluation Report" in output
        assert "## Overall Score" in output
        assert "## Category Breakdown" in output

    def test_includes_all_categories(self, minimal_transcript):
        ev = make_evaluation({"problem_understanding": 4, "iteration_quality": 2})
        output = markdown_formatter.format(ev, minimal_transcript)
        assert "Problem Understanding" in output
        assert "Iteration Quality" in output


class TestSuggestionGenerator:
    def test_suggests_for_low_scores(self):
        ev = make_evaluation({"problem_understanding": 1, "iteration_quality": 2})
        suggestions = generate_suggestions(ev)
        assert len(suggestions) > 0

    def test_no_suggestions_for_high_scores(self):
        ev = make_evaluation({"problem_understanding": 5, "iteration_quality": 4})
        suggestions = generate_suggestions(ev)
        assert len(suggestions) == 0

    def test_respects_max_suggestions(self):
        scores = {k: 1 for k in ["problem_understanding", "iteration_quality", "debugging_approach"]}
        ev = make_evaluation(scores)
        suggestions = generate_suggestions(ev, max_suggestions=2)
        assert len(suggestions) <= 2

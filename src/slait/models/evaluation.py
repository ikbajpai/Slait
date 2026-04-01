"""Evaluation data models — scores and the final evaluation result."""

from dataclasses import dataclass, field
from enum import Enum


class OverallLabel(str, Enum):
    poor = "Poor"
    below_average = "Below Average"
    adequate = "Adequate"
    good = "Good"
    excellent = "Excellent"


class Confidence(str, Enum):
    high = "high"
    medium = "medium"
    low = "low"


def label_for_score(score: float) -> OverallLabel:
    if score < 1.5:
        return OverallLabel.poor
    elif score < 2.5:
        return OverallLabel.below_average
    elif score < 3.5:
        return OverallLabel.adequate
    elif score < 4.5:
        return OverallLabel.good
    return OverallLabel.excellent


@dataclass
class CategoryScore:
    name: str
    display_name: str
    score: int                              # 1–5
    weight: float
    justification: str
    positive_evidence: list[str] = field(default_factory=list)
    negative_evidence: list[str] = field(default_factory=list)
    rule_signal_count: int = 0
    llm_signal_count: int = 0
    applicable: bool = True


@dataclass
class EvaluationResult:
    category_scores: list[CategoryScore]
    overall_score: float
    overall_label: OverallLabel
    confidence: Confidence
    qualitative_summary: str = ""
    warnings: list[str] = field(default_factory=list)
    source_path: str = ""

    def applicable_scores(self) -> list[CategoryScore]:
        return [c for c in self.category_scores if c.applicable]

    def top_scores(self, n: int = 3) -> list[CategoryScore]:
        return sorted(self.applicable_scores(), key=lambda c: c.score, reverse=True)[:n]

    def bottom_scores(self, n: int = 3) -> list[CategoryScore]:
        return sorted(self.applicable_scores(), key=lambda c: c.score)[:n]

"""Analysis data models — patterns, signals, and LLM assessments."""

from dataclasses import dataclass, field
from enum import Enum


class PatternType(str, Enum):
    clarification_asked = "clarification_asked"
    no_clarification = "no_clarification"
    plan_stated = "plan_stated"
    no_plan = "no_plan"
    error_encountered = "error_encountered"
    repeated_error = "repeated_error"
    correction_made = "correction_made"
    debugging_loop = "debugging_loop"
    solution_pivot = "solution_pivot"
    tool_redundant = "tool_redundant"
    tool_appropriate = "tool_appropriate"
    tool_ignored = "tool_ignored"


class SignalSource(str, Enum):
    rule_based = "rule_based"
    llm_based = "llm_based"


class SignalPolarity(str, Enum):
    positive = "positive"
    negative = "negative"


@dataclass
class Pattern:
    type: PatternType
    turn_range: tuple[int, int]
    confidence: float
    description: str
    detector_name: str


@dataclass
class Signal:
    source: SignalSource
    polarity: SignalPolarity
    description: str
    evidence_turns: list[int] = field(default_factory=list)
    weight: float = 1.0


@dataclass
class LLMAssessment:
    category: str
    assessment: str
    evidence: list[str] = field(default_factory=list)
    score_suggestion: int = 3
    confidence: float = 0.5
    raw_response: str = ""


@dataclass
class AnalysisResult:
    patterns: list[Pattern] = field(default_factory=list)
    llm_assessments: list[LLMAssessment] = field(default_factory=list)
    signals: dict[str, list[Signal]] = field(default_factory=dict)
    llm_available: bool = False
    warnings: list[str] = field(default_factory=list)

    def signals_for(self, category: str) -> list[Signal]:
        return self.signals.get(category, [])

    def llm_assessment_for(self, category: str) -> LLMAssessment | None:
        for a in self.llm_assessments:
            if a.category == category:
                return a
        return None

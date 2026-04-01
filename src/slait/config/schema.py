"""Typed configuration schema definitions."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class LLMConfig:
    provider: str = "anthropic"
    model: str = "claude-sonnet-4-6"
    temperature: float = 0.0
    max_tokens: int = 4096
    timeout_seconds: int = 60
    max_retries: int = 3


@dataclass(frozen=True)
class OutputConfig:
    format: str = "terminal"
    include_evidence: bool = True
    include_suggestions: bool = True
    max_suggestions: int = 5


@dataclass(frozen=True)
class AppConfig:
    llm: LLMConfig = field(default_factory=LLMConfig)
    output: OutputConfig = field(default_factory=OutputConfig)
    rubric: str = "default"
    log_level: str = "warning"

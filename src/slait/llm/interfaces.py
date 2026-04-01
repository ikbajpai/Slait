"""LLMClient protocol and response types."""

from dataclasses import dataclass
from typing import Protocol


@dataclass
class TokenUsage:
    prompt_tokens: int
    completion_tokens: int

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


@dataclass
class LLMResponse:
    content: str
    usage: TokenUsage
    latency_ms: int
    model: str


class LLMClient(Protocol):
    def complete(
        self,
        prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 4096,
        response_format: str = "json",
    ) -> LLMResponse:
        """Send prompt to LLM, return response. Raises LLMError on failure."""
        ...

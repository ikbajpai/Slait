"""Mock LLM adapter for testing — replays recorded responses deterministically."""

from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path

from slait.llm.interfaces import LLMResponse, TokenUsage

logger = logging.getLogger(__name__)


class MockAdapter:
    """Replays pre-recorded LLM responses keyed by prompt hash.

    If no recorded response exists for a prompt, returns a default response
    so tests don't fail hard on unrecorded prompts.
    """

    def __init__(self, responses_path: Path | None = None) -> None:
        self._responses: dict[str, str] = {}
        if responses_path and responses_path.exists():
            with responses_path.open() as f:
                self._responses = json.load(f)

    def complete(
        self,
        prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 4096,
        response_format: str = "json",
    ) -> LLMResponse:
        key = _prompt_hash(prompt)
        content = self._responses.get(key, self._default_response(response_format))
        logger.debug("MockAdapter: returning %s response for key %s", response_format, key[:8])
        word_count = len(prompt.split())
        return LLMResponse(
            content=content,
            usage=TokenUsage(prompt_tokens=word_count, completion_tokens=50),
            latency_ms=5,
            model="mock",
        )

    @staticmethod
    def _default_response(response_format: str) -> str:
        if response_format == "json":
            return json.dumps({
                "score": 3,
                "reasoning": "Mock evaluation: adequate performance.",
                "evidence": ["Mock evidence from transcript"],
                "confidence": 0.5,
            })
        return "Mock qualitative summary: the session showed adequate performance."


def _prompt_hash(prompt: str) -> str:
    return hashlib.sha256(prompt.encode()).hexdigest()

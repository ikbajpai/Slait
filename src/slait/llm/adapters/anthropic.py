"""Anthropic Claude adapter."""

from __future__ import annotations

import logging
import time

from slait.llm.interfaces import LLMResponse, TokenUsage
from slait.llm.retry import LLMError, with_retries

logger = logging.getLogger(__name__)


class AnthropicAdapter:
    def __init__(self, model: str, max_tokens: int, timeout: int, max_retries: int) -> None:
        try:
            import anthropic  # noqa: PLC0415
            self._client = anthropic.Anthropic()
        except ImportError as e:
            raise ImportError("anthropic package required: pip install anthropic") from e
        except Exception as e:
            raise LLMError(f"Failed to initialize Anthropic client: {e}") from e

        self._model = model
        self._max_tokens = max_tokens
        self._timeout = timeout
        self._max_retries = max_retries

    def complete(
        self,
        prompt: str,
        temperature: float = 0.0,
        max_tokens: int | None = None,
        response_format: str = "json",
    ) -> LLMResponse:
        import anthropic  # noqa: PLC0415

        tokens = max_tokens or self._max_tokens

        def _call() -> LLMResponse:
            t0 = time.monotonic()
            try:
                message = self._client.messages.create(
                    model=self._model,
                    max_tokens=tokens,
                    temperature=temperature,
                    messages=[{"role": "user", "content": prompt}],
                )
            except anthropic.RateLimitError as e:
                raise e  # retryable
            except anthropic.APIError as e:
                raise LLMError(f"Anthropic API error: {e}") from e

            latency_ms = int((time.monotonic() - t0) * 1000)
            content = message.content[0].text if message.content else ""
            usage = TokenUsage(
                prompt_tokens=message.usage.input_tokens,
                completion_tokens=message.usage.output_tokens,
            )
            logger.debug("Anthropic call: %dms, %d tokens", latency_ms, usage.total_tokens)
            return LLMResponse(
                content=content,
                usage=usage,
                latency_ms=latency_ms,
                model=self._model,
            )

        return with_retries(
            _call,
            max_retries=self._max_retries,
            retryable_exceptions=(anthropic.RateLimitError,),
        )

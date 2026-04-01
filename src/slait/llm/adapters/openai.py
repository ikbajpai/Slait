"""OpenAI adapter."""

from __future__ import annotations

import logging
import time

from slait.llm.interfaces import LLMResponse, TokenUsage
from slait.llm.retry import LLMError, with_retries

logger = logging.getLogger(__name__)


class OpenAIAdapter:
    def __init__(self, model: str, max_tokens: int, timeout: int, max_retries: int) -> None:
        try:
            import openai  # noqa: PLC0415
            self._client = openai.OpenAI()
        except ImportError as e:
            raise ImportError("openai package required: pip install openai") from e
        except Exception as e:
            raise LLMError(f"Failed to initialize OpenAI client: {e}") from e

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
        import openai  # noqa: PLC0415

        tokens = max_tokens or self._max_tokens

        def _call() -> LLMResponse:
            t0 = time.monotonic()
            kwargs: dict = {
                "model": self._model,
                "max_tokens": tokens,
                "temperature": temperature,
                "messages": [{"role": "user", "content": prompt}],
            }
            if response_format == "json":
                kwargs["response_format"] = {"type": "json_object"}

            try:
                response = self._client.chat.completions.create(**kwargs)
            except openai.RateLimitError as e:
                raise e  # retryable
            except openai.APIError as e:
                raise LLMError(f"OpenAI API error: {e}") from e

            latency_ms = int((time.monotonic() - t0) * 1000)
            content = response.choices[0].message.content or ""
            usage = TokenUsage(
                prompt_tokens=response.usage.prompt_tokens if response.usage else 0,
                completion_tokens=response.usage.completion_tokens if response.usage else 0,
            )
            logger.debug("OpenAI call: %dms, %d tokens", latency_ms, usage.total_tokens)
            return LLMResponse(
                content=content,
                usage=usage,
                latency_ms=latency_ms,
                model=self._model,
            )

        return with_retries(
            _call,
            max_retries=self._max_retries,
            retryable_exceptions=(openai.RateLimitError,),
        )

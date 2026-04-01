"""Retry and rate-limit handling for LLM calls."""

from __future__ import annotations

import logging
import time
from typing import Callable, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


class LLMError(Exception):
    """Raised when LLM call fails after all retries."""


def with_retries(
    fn: Callable[[], T],
    max_retries: int = 3,
    base_delay: float = 1.0,
    retryable_exceptions: tuple[type[Exception], ...] = (Exception,),
) -> T:
    """Call fn with exponential backoff. Raises LLMError after max_retries."""
    last_exc: Exception | None = None
    for attempt in range(max_retries + 1):
        try:
            return fn()
        except retryable_exceptions as exc:
            last_exc = exc
            if attempt == max_retries:
                break
            delay = base_delay * (2**attempt)
            logger.warning("LLM call failed (attempt %d/%d): %s. Retrying in %.1fs",
                           attempt + 1, max_retries, exc, delay)
            time.sleep(delay)

    raise LLMError(f"LLM call failed after {max_retries} retries") from last_exc

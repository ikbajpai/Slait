"""LLM client factory — instantiate the right adapter from config."""

from __future__ import annotations

import logging
import os

from slait.config.schema import AppConfig
from slait.llm.interfaces import LLMClient

logger = logging.getLogger(__name__)


def create_client(config: AppConfig) -> LLMClient | None:
    """Create an LLM client from config. Returns None if no API key is available."""
    provider = config.llm.provider.lower()

    if provider == "none":
        logger.info("LLM provider set to 'none'; running rule-based only")
        return None

    if provider == "anthropic":
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            logger.warning("ANTHROPIC_API_KEY not set; running rule-based only")
            return None
        from slait.llm.adapters.anthropic import AnthropicAdapter  # noqa: PLC0415
        return AnthropicAdapter(
            model=config.llm.model,
            max_tokens=config.llm.max_tokens,
            timeout=config.llm.timeout_seconds,
            max_retries=config.llm.max_retries,
        )

    if provider == "openai":
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            logger.warning("OPENAI_API_KEY not set; running rule-based only")
            return None
        from slait.llm.adapters.openai import OpenAIAdapter  # noqa: PLC0415
        return OpenAIAdapter(
            model=config.llm.model,
            max_tokens=config.llm.max_tokens,
            timeout=config.llm.timeout_seconds,
            max_retries=config.llm.max_retries,
        )

    logger.warning("Unknown LLM provider '%s'; running rule-based only", provider)
    return None

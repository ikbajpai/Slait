"""Load and validate YAML configuration, returning a typed AppConfig."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import yaml

from slait.config.schema import AppConfig, LLMConfig, OutputConfig

_DEFAULT_CONFIG_PATH = Path(__file__).parent.parent.parent.parent / "config" / "default.yaml"

logger = logging.getLogger(__name__)


def load_config(config_path: Path | None = None) -> AppConfig:
    """Load config from YAML file, falling back to defaults for missing keys."""
    path = config_path or _DEFAULT_CONFIG_PATH
    raw: dict[str, Any] = {}

    if path.exists():
        with path.open() as f:
            raw = yaml.safe_load(f) or {}
    else:
        logger.warning("Config file not found at %s; using defaults", path)

    return _parse_config(raw)


def _parse_config(raw: dict[str, Any]) -> AppConfig:
    llm_raw = raw.get("llm", {})
    output_raw = raw.get("output", {})

    llm = LLMConfig(
        provider=llm_raw.get("provider", "anthropic"),
        model=llm_raw.get("model", "claude-sonnet-4-6"),
        temperature=float(llm_raw.get("temperature", 0.0)),
        max_tokens=int(llm_raw.get("max_tokens", 4096)),
        timeout_seconds=int(llm_raw.get("timeout_seconds", 60)),
        max_retries=int(llm_raw.get("max_retries", 3)),
    )

    output = OutputConfig(
        format=output_raw.get("format", "terminal"),
        include_evidence=bool(output_raw.get("include_evidence", True)),
        include_suggestions=bool(output_raw.get("include_suggestions", True)),
        max_suggestions=int(output_raw.get("max_suggestions", 5)),
    )

    return AppConfig(
        llm=llm,
        output=output,
        rubric=str(raw.get("rubric", "default")),
        log_level=str(raw.get("log_level", "warning")),
    )

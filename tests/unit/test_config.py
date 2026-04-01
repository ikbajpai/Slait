"""Unit tests for config loading."""

import pytest
import yaml

from slait.config.loader import load_config, _parse_config
from slait.config.schema import AppConfig


def test_parse_empty_config():
    """Empty config dict should produce all defaults."""
    config = _parse_config({})
    assert isinstance(config, AppConfig)
    assert config.llm.provider == "anthropic"
    assert config.llm.temperature == 0.0
    assert config.output.format == "terminal"
    assert config.rubric == "default"


def test_parse_partial_config():
    raw = {"llm": {"provider": "openai", "model": "gpt-4o"}, "rubric": "debugging_session"}
    config = _parse_config(raw)
    assert config.llm.provider == "openai"
    assert config.llm.model == "gpt-4o"
    assert config.rubric == "debugging_session"
    # Non-specified fields should have defaults
    assert config.llm.temperature == 0.0


def test_load_config_from_file(tmp_path):
    cfg_file = tmp_path / "config.yaml"
    cfg_file.write_text(yaml.dump({"llm": {"provider": "none"}, "log_level": "debug"}))
    config = load_config(cfg_file)
    assert config.llm.provider == "none"
    assert config.log_level == "debug"


def test_load_config_missing_file(tmp_path):
    """Missing config file should not raise — falls back to defaults."""
    config = load_config(tmp_path / "nonexistent.yaml")
    assert isinstance(config, AppConfig)

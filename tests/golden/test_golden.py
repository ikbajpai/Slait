"""Golden tests — known transcripts with known expected evaluation outputs.

These tests catch unintended behavior changes during refactoring.
If a golden output changes, the test will fail and force an explicit
decision about whether the change is intentional.
"""

import json
from pathlib import Path

import pytest

from slait.config.schema import AppConfig, LLMConfig, OutputConfig
from slait.pipeline.runner import run

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"
TRANSCRIPTS_DIR = FIXTURES_DIR / "transcripts"
EXPECTED_DIR = FIXTURES_DIR / "expected_outputs"

NO_LLM_CONFIG = AppConfig(
    llm=LLMConfig(provider="none"),
    output=OutputConfig(format="json"),
    rubric="default",
)


def _get_golden_pairs():
    """Collect (transcript_path, expected_path) pairs from fixtures."""
    if not TRANSCRIPTS_DIR.exists():
        return []
    pairs = []
    for transcript in sorted(TRANSCRIPTS_DIR.glob("*.json")):
        expected = EXPECTED_DIR / f"{transcript.stem}_eval.json"
        if expected.exists():
            pairs.append((transcript, expected))
    return pairs


@pytest.mark.parametrize("transcript_path,expected_path", _get_golden_pairs())
def test_golden(transcript_path: Path, expected_path: Path):
    """Compare pipeline output to golden expected output."""
    actual_json = run(NO_LLM_CONFIG, transcript_path)
    actual = json.loads(actual_json)
    expected = json.loads(expected_path.read_text())

    # Check overall score is within 0.5 of expected (tolerance for float drift)
    assert abs(actual["overall"]["score"] - expected["overall"]["score"]) <= 0.5, (
        f"Overall score {actual['overall']['score']} differs from "
        f"expected {expected['overall']['score']} by more than 0.5"
    )

    # Check label matches
    assert actual["overall"]["label"] == expected["overall"]["label"], (
        f"Label mismatch: got '{actual['overall']['label']}', "
        f"expected '{expected['overall']['label']}'"
    )

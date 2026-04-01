"""Build LLM prompts from Jinja2 templates and transcript data."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, TemplateNotFound

from slait.models.transcript import StructuredTranscript

logger = logging.getLogger(__name__)

_PROMPTS_DIR = Path(__file__).parent.parent.parent.parent.parent / "config" / "prompts"
_MAX_EXCERPT_TURNS = 20  # Limit transcript excerpt to control token usage


def build_category_prompt(
    category: dict[str, Any],
    transcript: StructuredTranscript,
) -> str:
    """Build evaluation prompt for a single rubric category."""
    try:
        env = Environment(loader=FileSystemLoader(str(_PROMPTS_DIR)), autoescape=False)
        template = env.get_template("analysis_base.j2")
    except TemplateNotFound:
        logger.error("Prompt template not found at %s", _PROMPTS_DIR)
        return _fallback_prompt(category, transcript)

    # Select relevant turns (cap at _MAX_EXCERPT_TURNS)
    turns = transcript.turns
    start_turn = 0
    end_turn = min(len(turns) - 1, _MAX_EXCERPT_TURNS - 1)

    # For some categories focus on different turn ranges
    cat_name = category.get("name", "")
    if cat_name in ("debugging_approach", "iteration_quality") and transcript.turns_with_errors():
        error_turns = transcript.turns_with_errors()
        start_turn = max(0, error_turns[0].index - 1)
        end_turn = min(len(turns) - 1, start_turn + _MAX_EXCERPT_TURNS - 1)

    excerpt = transcript.excerpt(start_turn, end_turn)

    scale_desc = category.get("scale_descriptions", {})
    normalized_scale: dict[str, str] = {str(k): str(v) for k, v in scale_desc.items()}

    return template.render(
        category={**category, "scale_descriptions": normalized_scale},
        transcript_excerpt=excerpt,
        start_turn=start_turn,
        end_turn=end_turn,
    )


def build_summary_prompt(
    evaluation_data: dict[str, Any],
) -> str:
    """Build prompt for qualitative summary generation."""
    try:
        env = Environment(loader=FileSystemLoader(str(_PROMPTS_DIR)), autoescape=False)
        template = env.get_template("summary_generation.j2")
        return template.render(**evaluation_data)
    except TemplateNotFound:
        logger.error("Summary template not found")
        return ""


def _fallback_prompt(category: dict[str, Any], transcript: StructuredTranscript) -> str:
    """Minimal fallback if template loading fails."""
    excerpt = transcript.excerpt(0, min(len(transcript.turns) - 1, 15))
    return (
        f"Evaluate the following transcript for '{category.get('display_name', 'quality')}'.\n"
        f"Score 1-5. Respond with JSON: "
        '{"score": <int>, "reasoning": "<str>", "evidence": ["<str>"], "confidence": <float>}\n\n'
        f"Transcript:\n{excerpt}"
    )

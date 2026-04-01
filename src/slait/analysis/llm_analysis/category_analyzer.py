"""Run LLM-based evaluation for each rubric category."""

from __future__ import annotations

import json
import logging
from typing import Any

from slait.analysis.llm_analysis.prompt_builder import build_category_prompt
from slait.llm.interfaces import LLMClient
from slait.models.analysis import LLMAssessment
from slait.models.transcript import StructuredTranscript

logger = logging.getLogger(__name__)


def analyze_categories(
    transcript: StructuredTranscript,
    categories: list[dict[str, Any]],
    llm_client: LLMClient,
) -> list[LLMAssessment]:
    """Run LLM evaluation for each rubric category. Returns empty list on total failure."""
    assessments: list[LLMAssessment] = []

    for category in categories:
        method = category.get("evaluation_method", "hybrid")
        if method == "rule_based":
            logger.debug("Skipping LLM for rule_based category: %s", category["name"])
            continue

        assessment = _evaluate_category(transcript, category, llm_client)
        if assessment:
            assessments.append(assessment)

    return assessments


def _evaluate_category(
    transcript: StructuredTranscript,
    category: dict[str, Any],
    llm_client: LLMClient,
) -> LLMAssessment | None:
    cat_name = category["name"]
    prompt = build_category_prompt(category, transcript)

    try:
        response = llm_client.complete(
            prompt=prompt,
            temperature=0.0,
            response_format="json",
        )
        return _parse_response(cat_name, response.content)
    except Exception as exc:
        logger.warning("LLM evaluation failed for category '%s': %s", cat_name, exc)
        return None


def _parse_response(category: str, raw: str) -> LLMAssessment | None:
    """Parse LLM JSON response into LLMAssessment. Returns None on parse failure."""
    try:
        # Strip markdown code fences if present
        content = raw.strip()
        if content.startswith("```"):
            lines = content.split("\n")
            content = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

        data = json.loads(content)
    except json.JSONDecodeError:
        logger.warning("Failed to parse LLM JSON response for '%s': %s", category, raw[:200])
        return None

    score = data.get("score", 3)
    try:
        score = int(score)
        score = max(1, min(5, score))  # Clamp to [1, 5]
    except (TypeError, ValueError):
        score = 3

    confidence = float(data.get("confidence", 0.5))
    confidence = max(0.0, min(1.0, confidence))

    evidence = data.get("evidence", [])
    if not isinstance(evidence, list):
        evidence = [str(evidence)]

    return LLMAssessment(
        category=category,
        assessment=str(data.get("reasoning", "")),
        evidence=evidence,
        score_suggestion=score,
        confidence=confidence,
        raw_response=raw,
    )

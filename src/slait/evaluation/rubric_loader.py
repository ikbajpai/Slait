"""Load and validate rubric YAML files."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)

_RUBRICS_DIR = Path(__file__).parent.parent.parent.parent / "config" / "rubrics"
_REQUIRED_CATEGORY_FIELDS = {"name", "display_name", "weight", "description"}


class RubricError(Exception):
    """Raised when a rubric file is invalid."""


def load_rubric(rubric_name_or_path: str) -> dict[str, Any]:
    """Load a rubric by name (from config/rubrics/) or by file path."""
    path = _resolve_path(rubric_name_or_path)

    if not path.exists():
        raise RubricError(f"Rubric not found: {path}")

    with path.open() as f:
        data = yaml.safe_load(f)

    if not isinstance(data, dict):
        raise RubricError(f"Rubric file {path} must be a YAML mapping")

    _validate(data, path)
    return data


def _resolve_path(rubric_name_or_path: str) -> Path:
    # If it looks like a path, use it directly
    if "/" in rubric_name_or_path or rubric_name_or_path.endswith(".yaml"):
        return Path(rubric_name_or_path)
    return _RUBRICS_DIR / f"{rubric_name_or_path}.yaml"


def _validate(data: dict[str, Any], path: Path) -> None:
    if "categories" not in data:
        raise RubricError(f"Rubric {path} missing 'categories' key")

    categories = data["categories"]
    if not isinstance(categories, list) or not categories:
        raise RubricError(f"Rubric {path}: 'categories' must be a non-empty list")

    total_weight = 0.0
    for cat in categories:
        missing = _REQUIRED_CATEGORY_FIELDS - set(cat.keys())
        if missing:
            raise RubricError(f"Rubric category missing fields: {missing}")
        total_weight += float(cat.get("weight", 0))

    if not (0.95 <= total_weight <= 1.05):
        logger.warning(
            "Rubric %s: category weights sum to %.2f (expected ~1.0); normalizing",
            path.name, total_weight,
        )
        # Normalize
        for cat in categories:
            cat["weight"] = float(cat["weight"]) / total_weight

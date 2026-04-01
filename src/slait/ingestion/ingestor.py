"""Main ingestion orchestrator — detect format, parse, validate."""

from __future__ import annotations

import logging
from pathlib import Path

from slait.ingestion.formats.json_handler import JsonHandler
from slait.ingestion.formats.markdown_handler import MarkdownHandler
from slait.ingestion.formats.plaintext_handler import PlaintextHandler
from slait.models.transcript import RawTranscript

logger = logging.getLogger(__name__)

_HANDLERS = sorted(
    [JsonHandler(), MarkdownHandler(), PlaintextHandler()],
    key=lambda h: h.priority,
    reverse=True,  # Highest priority first
)


class IngestionError(Exception):
    """Raised when a transcript cannot be ingested."""


def ingest(path: Path) -> RawTranscript:
    """Read a transcript file, detect format, validate, return RawTranscript."""
    if not path.exists():
        raise IngestionError(f"File not found: {path}")

    try:
        content = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        try:
            content = path.read_text(encoding="latin-1")
            logger.warning("File %s not UTF-8; decoded as latin-1", path)
        except Exception as exc:
            raise IngestionError(f"Cannot read file {path}: {exc}") from exc

    if not content.strip():
        raise IngestionError(f"File is empty: {path}")

    for handler in _HANDLERS:
        if handler.can_handle(path, content):
            logger.debug("Using %s handler for %s", handler.name, path.name)
            try:
                raw = handler.parse(content, str(path))
            except ValueError as exc:
                logger.warning("Handler %s failed: %s; trying next", handler.name, exc)
                continue

            _validate(raw)
            if raw.validation_warnings:
                for w in raw.validation_warnings:
                    logger.info("Ingestion warning [%s]: %s", path.name, w)

            return raw

    raise IngestionError(f"No handler could parse: {path}")


def _validate(raw: RawTranscript) -> None:
    """Fatal validation — raises IngestionError for unrecoverable issues."""
    content = raw.raw_content.strip()
    if len(content) < 10:
        raise IngestionError("Transcript content too short to be a valid session")

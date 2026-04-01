"""Transcript ingestion — read files, detect format, validate."""

from slait.ingestion.ingestor import IngestionError, ingest

__all__ = ["ingest", "IngestionError"]

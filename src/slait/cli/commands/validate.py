"""slait validate command — check if a transcript file is parseable."""

from __future__ import annotations

import sys
from pathlib import Path

import click

from slait.ingestion.ingestor import IngestionError, ingest
from slait.parsing.parser import parse


@click.command("validate")
@click.argument("path", type=click.Path(exists=True, path_type=Path))
@click.option("--verbose", "-v", is_flag=True, default=False,
              help="Show turn-by-turn parse details")
def validate_command(path: Path, verbose: bool) -> None:
    """Check if a transcript file is parseable by SLAIT."""
    click.echo(f"Validating: {path.name}")

    try:
        raw = ingest(path)
    except IngestionError as exc:
        click.echo(f"[FAIL] Ingestion failed: {exc}", err=True)
        sys.exit(1)

    click.echo(f"[OK]   Format detected: {raw.format_detected.value}")

    if raw.validation_warnings:
        for w in raw.validation_warnings:
            click.echo(f"[WARN] {w}")

    transcript = parse(raw)
    meta = transcript.session_metadata

    click.echo(f"[OK]   Turns parsed: {meta.total_turns} "
               f"({meta.user_turns} user, {meta.assistant_turns} assistant)")
    click.echo(f"[OK]   Code blocks: {meta.total_code_blocks}")
    click.echo(f"[OK]   Tool calls: {meta.total_tool_calls}")

    if verbose:
        click.echo("\nTurn breakdown:")
        for turn in transcript.turns:
            speaker = turn.speaker.value.capitalize()
            extras = []
            if turn.has_code:
                extras.append(f"{len(turn.code_blocks)} code block(s)")
            if turn.has_tools:
                extras.append(f"{len(turn.tool_calls)} tool call(s)")
            if turn.has_errors:
                extras.append(f"{len(turn.error_blocks)} error(s)")
            extra_str = f" [{', '.join(extras)}]" if extras else ""
            preview = turn.content[:60].replace("\n", " ")
            click.echo(f"  [{turn.index:3d}] {speaker:10s}{extra_str}: {preview}...")

    if meta.total_turns < 2:
        click.echo("[WARN] Fewer than 2 turns detected — evaluation may be limited")

    click.echo("\nValidation passed.")

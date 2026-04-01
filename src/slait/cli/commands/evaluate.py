"""slait evaluate command."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

import click

from slait.config.loader import load_config
from slait.config.schema import AppConfig
from slait.pipeline.runner import PipelineError, run


@click.command("evaluate")
@click.argument("path", type=click.Path(exists=True, path_type=Path))
@click.option("--rubric", "-r", default=None, help="Rubric name or path (default: from config)")
@click.option(
    "--format", "-f", "output_format",
    type=click.Choice(["json", "markdown", "terminal"], case_sensitive=False),
    default=None,
    help="Output format (default: from config)",
)
@click.option("--output", "-o", type=click.Path(path_type=Path), default=None,
              help="Write output to file instead of stdout")
@click.option("--no-llm", is_flag=True, default=False,
              help="Skip LLM analysis; use rule-based scoring only")
@click.option("--config-file", type=click.Path(exists=True, path_type=Path), default=None,
              help="Path to config YAML (default: config/default.yaml)")
@click.option("--verbose", "-v", is_flag=True, default=False, help="Verbose logging")
@click.pass_context
def evaluate_command(
    ctx: click.Context,
    path: Path,
    rubric: str | None,
    output_format: str | None,
    output: Path | None,
    no_llm: bool,
    config_file: Path | None,
    verbose: bool,
) -> None:
    """Evaluate an AI coding session transcript."""
    if verbose:
        logging.basicConfig(level=logging.DEBUG)
    else:
        logging.basicConfig(level=logging.WARNING)

    config = load_config(config_file)

    # Apply CLI overrides
    if rubric or output_format or no_llm:
        from dataclasses import replace  # noqa: PLC0415
        llm_cfg = config.llm
        if no_llm:
            llm_cfg = replace(llm_cfg, provider="none")
        output_cfg = config.output
        if output_format:
            output_cfg = replace(output_cfg, format=output_format)
        config = replace(
            config,
            rubric=rubric or config.rubric,
            llm=llm_cfg,
            output=output_cfg,
        )

    paths = _collect_paths(path)

    if not paths:
        click.echo("No transcript files found.", err=True)
        sys.exit(1)

    for transcript_path in paths:
        if len(paths) > 1:
            click.echo(f"\n--- {transcript_path.name} ---", err=True)
        try:
            rendered = run(config, transcript_path, output)
            if output is None:
                click.echo(rendered)
        except PipelineError as exc:
            click.echo(f"Error: {exc}", err=True)
            if len(paths) == 1:
                sys.exit(1)


def _collect_paths(path: Path) -> list[Path]:
    if path.is_file():
        return [path]
    # Directory: find all transcript files
    extensions = {".json", ".md", ".markdown", ".txt"}
    return sorted(p for p in path.iterdir() if p.suffix.lower() in extensions)

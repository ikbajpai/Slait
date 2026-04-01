"""Click CLI application — top-level group and command registration."""

import click

from slait import __version__
from slait.cli.commands.evaluate import evaluate_command
from slait.cli.commands.validate import validate_command


@click.group()
@click.version_option(version=__version__, prog_name="slait")
def cli() -> None:
    """SLAIT — Session Log Analysis & Insight Tool.

    Evaluate AI coding session transcripts for engineering workflow quality.

    \b
    Examples:
      slait evaluate session.json
      slait evaluate session.json --format markdown --output report.md
      slait evaluate session.json --rubric debugging_session
      slait evaluate session.json --no-llm
      slait validate session.json
    """


cli.add_command(evaluate_command, name="evaluate")
cli.add_command(validate_command, name="validate")

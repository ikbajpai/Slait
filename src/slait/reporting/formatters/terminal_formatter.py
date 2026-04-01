"""Terminal formatter — uses Rich for color and layout."""

from __future__ import annotations

import io
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from slait.models.evaluation import EvaluationResult
from slait.models.transcript import StructuredTranscript

name = "terminal"
file_extension = ".txt"

_SCORE_COLORS = {1: "red", 2: "dark_orange", 3: "yellow", 4: "green", 5: "bright_green"}
_SCORE_BARS = {1: "█░░░░", 2: "██░░░", 3: "███░░", 4: "████░", 5: "█████"}


def format(evaluation: EvaluationResult, transcript: StructuredTranscript) -> str:  # noqa: A001
    buf = io.StringIO()
    console = Console(file=buf, highlight=False, width=100)
    meta = transcript.session_metadata
    source_name = Path(evaluation.source_path).name if evaluation.source_path else "Unknown"

    # Header panel
    score_color = _SCORE_COLORS.get(round(evaluation.overall_score), "white")
    bar = _SCORE_BARS.get(round(evaluation.overall_score), "?????")
    header = (
        f"[bold]SLAIT Evaluation[/bold] — [dim]{source_name}[/dim]\n"
        f"Turns: {meta.total_turns}  •  Tool Calls: {meta.total_tool_calls}  "
        f"•  Code Blocks: {meta.total_code_blocks}\n\n"
        f"Overall: [{score_color}][bold]{evaluation.overall_score}/5[/bold][/{score_color}] "
        f"— {evaluation.overall_label.value}   [{score_color}]{bar}[/{score_color}]   "
        f"Confidence: {evaluation.confidence.value.capitalize()}"
    )
    console.print(Panel(header, expand=False))

    # Summary
    if evaluation.qualitative_summary:
        console.print(Panel(evaluation.qualitative_summary, title="Summary", expand=False))

    # Category table
    table = Table(title="Category Scores", show_header=True, header_style="bold")
    table.add_column("Category", style="", min_width=28)
    table.add_column("Score", justify="center", min_width=6)
    table.add_column("Bar", justify="left", min_width=7)
    table.add_column("Weight", justify="right", min_width=7)

    for cs in evaluation.category_scores:
        color = _SCORE_COLORS.get(cs.score, "white") if cs.applicable else "dim"
        score_str = f"{cs.score}/5" if cs.applicable else "N/A"
        bar_str = _SCORE_BARS.get(cs.score, "—") if cs.applicable else "—"
        table.add_row(
            cs.display_name,
            f"[{color}]{score_str}[/{color}]",
            f"[{color}]{bar_str}[/{color}]",
            f"{cs.weight:.0%}",
        )
    console.print(table)

    # Detailed scores
    console.print("\n[bold]Detailed Analysis[/bold]")
    for cs in evaluation.category_scores:
        color = _SCORE_COLORS.get(cs.score, "white") if cs.applicable else "dim"
        console.print(
            f"\n[bold]{cs.display_name}[/bold] — [{color}]{cs.score}/5[/{color}]"
            if cs.applicable else f"\n[bold]{cs.display_name}[/bold] — [dim]N/A[/dim]"
        )
        console.print(f"  {cs.justification}")
        if cs.positive_evidence:
            console.print("  [green]✓[/green] " + "\n  [green]✓[/green] ".join(cs.positive_evidence[:2]))
        if cs.negative_evidence:
            console.print("  [red]✗[/red] " + "\n  [red]✗[/red] ".join(cs.negative_evidence[:2]))

    # Suggestions
    if hasattr(evaluation, "_suggestions") and evaluation._suggestions:  # type: ignore[attr-defined]
        console.print("\n[bold]Improvement Suggestions[/bold]")
        for i, s in enumerate(evaluation._suggestions, 1):  # type: ignore[attr-defined]
            console.print(f"  {i}. {s}")

    # Warnings
    if evaluation.warnings:
        console.print("\n[dim]Evaluation Notes:[/dim]")
        for w in evaluation.warnings:
            console.print(f"  [dim]• {w}[/dim]")

    return buf.getvalue()

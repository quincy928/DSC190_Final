"""Typer command-line interface for the onboard tool."""

from pathlib import Path
from typing import Annotated

import typer

from onboard.ams_groups import load_tables
from onboard.clean.pipeline import clean_roster
from onboard.files import read_roster
from onboard.message import coach_message, summary
from onboard.outputs import CsvExporter

app = typer.Typer(no_args_is_help=True)


@app.callback()
def main() -> None:
    """Turn messy coach rosters into upload-ready athlete account files."""
    # Having a callback keeps `clean` as a named subcommand while it is the only one.


@app.command()
def clean(
    roster: Annotated[
        Path, typer.Argument(exists=True, dir_okay=False, help="Roster CSV from a coach.")
    ],
    out: Annotated[
        Path, typer.Option(file_okay=False, help="Folder for the output files.")
    ] = Path("out"),
    sender: Annotated[str, typer.Option(help="Name to sign the coach email with.")] = "Carter",
) -> None:
    """Clean a roster and write the import file, review list, issues and coach email."""
    try:
        raw = read_roster(roster)
        athletes, issues = clean_roster(raw, load_tables())
        CsvExporter().export(athletes, issues, out)
        message = coach_message(athletes, issues, sender)
        (out / "coach_message.txt").write_text(message, encoding="utf-8")
    except (ValueError, OSError) as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(1) from error
    typer.echo(summary(len(raw), athletes, issues))
    typer.echo(f"Files written to {out}")

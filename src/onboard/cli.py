"""Typer command-line interface for the onboard tool."""

from pathlib import Path
from typing import Annotated

import typer

from onboard.ams_groups import load_tables
from onboard.clean.pipeline import clean_roster
from onboard.files import read_roster
from onboard.outputs import CsvExporter, uploadable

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
) -> None:
    """Clean a roster and write the AMS import file."""
    try:
        athletes, issues = clean_roster(read_roster(roster), load_tables())
        CsvExporter().export(athletes, issues, out)
    except (ValueError, OSError) as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(1) from error
    ready = uploadable(athletes, issues)
    for issue in issues:
        if issue.level == "ERROR":
            typer.echo(f"{issue.athlete}: {issue.message}. {issue.suggested_fix}.")
    typer.echo(f"Wrote {len(ready)} of {len(athletes)} athletes to {out / 'cleaned.csv'}")

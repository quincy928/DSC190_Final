"""Typer command-line interface for the onboard tool."""

from pathlib import Path
from typing import Annotated

import typer

from onboard.clean.pipeline import clean_roster
from onboard.files import read_roster, read_sports, write_outputs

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
    sports: Annotated[
        Path | None,
        typer.Option(exists=True, dir_okay=False, help="Custom sports list, one per line."),
    ] = None,
) -> None:
    """Clean a roster and write the import file, change log and email draft."""
    try:
        athletes, ignored = read_roster(roster)
        result = clean_roster(athletes, read_sports(sports))
        write_outputs(result, "Email draft coming soon.\n", out)
    except (ValueError, OSError) as error:
        typer.echo(f"Error: {error}", err=True)
        raise typer.Exit(1) from error
    if ignored:
        typer.echo(f"Ignored columns: {', '.join(ignored)}")
    typer.echo(f"Wrote 4 files to {out}")

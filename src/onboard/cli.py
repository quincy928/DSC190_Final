"""Typer command-line interface for the onboard tool."""

import typer

app = typer.Typer(no_args_is_help=True)


@app.callback()
def main() -> None:
    """Turn messy coach rosters into upload-ready athlete account files."""
    # Having a callback keeps `clean` as a named subcommand while it is the only one.


@app.command()
def clean() -> None:
    """Clean a coach-provided roster CSV."""
    typer.echo("not implemented")

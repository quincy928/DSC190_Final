"""Typer command-line interface for the onboard tool."""

import typer

app = typer.Typer(help="Clean coach rosters and onboard athletes into AMS, VALD, and Catapult.")


@app.command()
def clean() -> None:
    """Clean a coach-provided roster CSV."""
    typer.echo("not implemented")


@app.command()
def run() -> None:
    """Create athlete accounts on each platform (dry run unless --commit)."""
    typer.echo("not implemented")


@app.command()
def report() -> None:
    """Draft an email summarizing changes and missing data."""
    typer.echo("not implemented")

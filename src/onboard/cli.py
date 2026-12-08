"""Command-line interface for the onboard tool."""

import argparse
import sys
from pathlib import Path

from onboard.ams_groups import load_tables
from onboard.clean.pipeline import clean_roster
from onboard.message import coach_message, summary
from onboard.outputs import CsvExporter
from onboard.roster import read_roster


def clean(roster: Path, out: Path, sender: str) -> None:
    """Read a roster, validate it, then write every output file."""
    raw = read_roster(roster)
    athletes, issues = clean_roster(raw, load_tables())
    CsvExporter().export(athletes, issues, out)
    message = coach_message(athletes, issues, sender)
    (out / "coach_message.txt").write_text(message, encoding="utf-8")
    print(summary(len(raw), athletes, issues))
    print(f"Files written to {out}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="onboard", description="Turn messy coach rosters into an AMS import file."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    help_text = "clean a roster and write the import file, review list, issues and coach email"
    command = commands.add_parser("clean", help=help_text, description=help_text.capitalize())
    command.add_argument("roster", type=Path, help="roster CSV from a coach")
    command.add_argument(
        "--out", type=Path, default=Path("out"), help="folder for the output files (default: out)"
    )
    command.add_argument(
        "--sender", default="Carter", help="name to sign the coach email with (default: Carter)"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        clean(args.roster, args.out, args.sender)
    except (ValueError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0

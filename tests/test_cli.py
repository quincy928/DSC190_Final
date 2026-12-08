"""End-to-end tests of the clean command."""

from pathlib import Path

import pandas as pd
from typer.testing import CliRunner

from onboard.accounts import AMS_COLUMNS
from onboard.cli import app

ROSTER = Path(__file__).parent.parent / "examples" / "roster.csv"


def test_clean_example_roster(tmp_path: Path) -> None:
    result = CliRunner().invoke(app, ["clean", str(ROSTER), "--out", str(tmp_path)])
    assert result.exit_code == 0, result.output
    assert {path.name for path in tmp_path.iterdir()} == {
        "cleaned_roster.csv", "ams_import.csv", "changes.csv", "email_draft.txt",
    }  # fmt: skip

    ams = pd.read_csv(tmp_path / "ams_import.csv")
    assert list(ams.columns) == AMS_COLUMNS
    assert len(ams) == 15
    assert ams["username"].is_unique
    assert ams["active"].all()

    email = (tmp_path / "email_draft.txt").read_text(encoding="utf-8")
    assert "Jordan Lee: missing date of birth, email" in email
    assert not any(password in email for password in ams["password"])


def test_custom_sports_list(tmp_path: Path) -> None:
    sports = tmp_path / "sports.txt"
    sports.write_text("Ultimate Frisbee\n", encoding="utf-8")
    roster = tmp_path / "roster.csv"
    roster.write_text("First,Last,Sport\nLiam,Walsh,ultimate frisbe\n", encoding="utf-8")
    out = tmp_path / "out"
    args = ["clean", str(roster), "--out", str(out), "--sports", str(sports)]
    assert CliRunner().invoke(app, args).exit_code == 0
    assert pd.read_csv(out / "cleaned_roster.csv")["sport"].tolist() == ["Ultimate Frisbee"]


def test_roster_without_names_fails_clearly(tmp_path: Path) -> None:
    roster = tmp_path / "roster.csv"
    roster.write_text("Email\na@example.edu\n", encoding="utf-8")
    result = CliRunner().invoke(app, ["clean", str(roster), "--out", str(tmp_path / "out")])
    assert result.exit_code == 1
    assert "first name" in result.output

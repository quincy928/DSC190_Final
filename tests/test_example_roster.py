"""Run the CLI on examples/roster.csv and check every output row against the spec."""

import csv
from pathlib import Path

import pytest

from onboard.ams_groups import load_tables
from onboard.cli import main

ROSTER = Path(__file__).parent.parent / "examples" / "roster.csv"
TABLES = load_tables()
COLUMNS = [
    "First name", "Last name", "Email Address", "Date of Birth", "Sex", "Phone number", "Group",
    "Role", "Role2", "Role3", "Role4",
]  # fmt: skip


def read(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


@pytest.fixture(scope="module")
def out(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("out")
    assert main(["clean", str(ROSTER), "--out", str(folder), "--sender", "Pat"]) == 0
    return folder


def test_cleaned_rows_meet_every_invariant(out: Path) -> None:
    rows = read(out / "cleaned.csv")
    assert len(rows) == 12
    for row in rows:
        assert list(row) == COLUMNS
        group = row["Group"]
        assert group in TABLES.roles
        assert group not in TABLES.excluded
        assert group not in TABLES.parents

        roles = [row[column] for column in COLUMNS[-4:]]
        expected = TABLES.roles[group]
        assert roles == expected + [""] * (4 - len(expected))
        assert roles[0] == "All ICA Athletes"
        xc_roles = {"Men's Cross Country": "Male", "Women's Cross Country": "Female"}
        carried = [role for role in roles if role in xc_roles]
        assert len(carried) <= 1
        assert all(xc_roles[role] == row["Sex"] for role in carried)

        for column in ("First name", "Last name", "Email Address", "Sex", "Group", "Role", "Role2"):
            assert row[column].strip()
        assert row["Sex"] in ("Male", "Female")


def test_both_cross_country_groups_are_covered(out: Path) -> None:
    groups = {row["Group"] for row in read(out / "cleaned.csv")}
    assert {"Men's Cross Country_Current", "Women's Cross Country_Current"} <= groups


def test_every_row_is_cleaned_reviewed_or_a_dropped_duplicate(out: Path) -> None:
    review = read(out / "needs_review.csv")
    dropped = [issue for issue in read(out / "issues.csv") if issue["field"] == "Row"]
    cleaned = read(out / "cleaned.csv")
    assert len(cleaned) + len(review) + len(dropped) == len(read(ROSTER))
    originals = read(ROSTER)
    for row in review:
        assert row.pop("errors")
        assert row in originals


def test_errors_and_warnings_have_a_suggested_fix(out: Path) -> None:
    issues = read(out / "issues.csv")
    assert list(issues[0]) == ["row", "athlete", "field", "level", "message", "suggested_fix"]
    assert {issue["level"] for issue in issues} == {"ERROR", "WARNING", "FIX"}
    assert all(issue["suggested_fix"] for issue in issues if issue["level"] != "FIX")


def test_coach_message(out: Path) -> None:
    message = (out / "coach_message.txt").read_text(encoding="utf-8")
    assert "27 athletes and 12 are ready" in message
    assert message.index("Ben Foster: I need their email.") < message.index("DeShawn Carter:")
    assert message.endswith("Thanks!\nPat\n")


def test_clean_roster_removes_old_issues_file(tmp_path: Path) -> None:
    roster = tmp_path / "roster.csv"
    roster.write_text(
        "First name,Last name,Email Address,Date of Birth,Sex,Sport\n"
        "Ana,Li,ana@example.edu,2006-03-04,Female,Golf_Current\n",
        encoding="utf-8",
    )
    (tmp_path / "issues.csv").write_text("old", encoding="utf-8")
    assert main(["clean", str(roster), "--out", str(tmp_path)]) == 0
    assert not (tmp_path / "issues.csv").exists()
    assert read(tmp_path / "needs_review.csv") == []


def test_roster_without_names_fails_clearly(tmp_path: Path, capsys) -> None:
    roster = tmp_path / "roster.csv"
    roster.write_text("Email\na@example.edu\n", encoding="utf-8")
    assert main(["clean", str(roster), "--out", str(tmp_path / "out")]) == 1
    assert "First name" in capsys.readouterr().err


def test_summary_rows_add_up(tmp_path: Path, capsys) -> None:
    assert main(["clean", str(ROSTER), "--out", str(tmp_path)]) == 0
    numbers = dict(line.rsplit(":", 1) for line in capsys.readouterr().out.splitlines() if ":" in line)
    assert int(numbers["Rows in"]) - int(numbers["Duplicates removed"]) == 27

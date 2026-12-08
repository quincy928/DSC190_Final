"""Tests for the ERROR, WARNING and FIX rules in docs/VALIDATION_RULES.md."""

from dataclasses import replace
from datetime import date

import pytest

from onboard.ams_groups import GroupTables, load_tables
from onboard.clean.normalize import check_name
from onboard.clean.pipeline import clean_roster
from onboard.models import Athlete, Issue
from onboard.outputs import uploadable

TABLES = load_tables()
TODAY = date(2026, 12, 8)
MAYA = Athlete(
    2, "Maya", "Chen", "mchen@example.edu", "2006-03-14", "Female", "(858) 555-0102",
    "Women's Soccer_Current",
)  # fmt: skip


def run(*athletes: Athlete, tables: GroupTables = TABLES) -> tuple[list[Athlete], list[Issue]]:
    return clean_roster(list(athletes), tables, TODAY)


def levels(issues: list[Issue]) -> set[tuple[str, str]]:
    return {(issue.field, issue.level) for issue in issues}


def test_valid_row_has_no_issues() -> None:
    [athlete], issues = run(MAYA)
    assert issues == []
    assert athlete.roles == ["All ICA Athletes", "Women's Soccer"]


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"first_name": " "}, "First name"),
        ({"last_name": ""}, "Last name"),
        ({"email": ""}, "Email Address"),
        ({"email": "n/a"}, "Email Address"),
        ({"email": "mchen@example"}, "Email Address"),
        ({"sex": "", "group": "soccer"}, "Sex"),
        ({"sex": ""}, "Sex"),
        ({"sex": "X"}, "Sex"),
        ({"sex": "Male"}, "Sex"),  # contradicts Women's Soccer
        ({"group": ""}, "Group"),
        ({"group": "track"}, "Group"),
        ({"group": "Ultimate Frisbee"}, "Group"),
        ({"group": "javelins"}, "Group"),
        ({"group": "Concussion_Current"}, "Group"),
        ({"group": "Post-Op_Current"}, "Group"),
    ],
)
def test_error_rules_block_upload(change: dict[str, str], field: str) -> None:
    athletes, issues = run(replace(MAYA, **change))
    assert (field, "ERROR") in levels(issues)
    assert uploadable(athletes, issues) == []
    assert all(issue.suggested_fix for issue in issues if issue.level == "ERROR")


@pytest.mark.parametrize("target", [*TABLES.parents, *TABLES.excluded])
def test_parent_and_excluded_targets_are_errors(target: str) -> None:
    """Guards against a bad alias being added to the table later."""
    tables = replace(TABLES, exact={"oops": target})
    _, issues = run(replace(MAYA, group="oops"), tables=tables)
    assert ("Group", "ERROR") in levels(issues)


def test_repeated_email_is_an_error_on_the_later_row() -> None:
    _, issues = run(MAYA, replace(MAYA, row=3, first_name="Ava"))
    assert [(i.row, i.field, i.level) for i in issues] == [(3, "Email Address", "ERROR")]


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"last_name": "Ch3n"}, "Last name"),
        ({"email": "mchen@gmial.com"}, "Email Address"),
        ({"email": "mchen@ucsd.edi"}, "Email Address"),
        ({"dob": ""}, "Date of Birth"),
        ({"dob": "sometime"}, "Date of Birth"),
        ({"dob": "2016-03-14"}, "Date of Birth"),
        ({"dob": "1990-03-14"}, "Date of Birth"),
        ({"phone": "555-0102"}, "Phone number"),
        ({"group": "womens socer"}, "Group"),
        ({"sex": "Male", "group": "mxc"}, "Role"),
    ],
)
def test_warning_rules_keep_the_row(change: dict[str, str], field: str) -> None:
    athletes, issues = run(replace(MAYA, **change))
    assert (field, "WARNING") in levels(issues)
    assert len(uploadable(athletes, issues)) == 1
    assert all(issue.suggested_fix for issue in issues if issue.level == "WARNING")


def test_domain_typo_is_suggested_but_not_applied() -> None:
    [athlete], [issue] = run(replace(MAYA, email="mchen@gmial.com"))
    assert athlete.email == "mchen@gmial.com"
    assert "mchen@gmail.com" in issue.suggested_fix


def test_same_person_with_two_emails_is_a_warning() -> None:
    _, issues = run(MAYA, replace(MAYA, row=3, email="maya@example.edu"))
    assert [(i.row, i.level) for i in issues] == [(3, "WARNING")]


@pytest.mark.parametrize(
    ("field", "raw", "expected"),
    [
        ("email", " (MChen@Example.edu) ", "mchen@example.edu"),
        ("sex", "f", "Female"),
        ("sex", "W", "Female"),
        ("sex", "women", "Female"),
        ("dob", "3/14/2006", "2006-03-14"),
        ("dob", "03-04-06", "2006-03-04"),
        ("dob", "March 4, 2006", "2006-03-04"),
        ("dob", "4-Mar-06", "2006-03-04"),
        ("dob", "25/12/2005", "2005-12-25"),
        ("phone", "858.555.0102", "(858) 555-0102"),
        ("phone", "+1 858 555 0102", "(858) 555-0102"),
        ("group", "wsoc", "Women's Soccer_Current"),
    ],
)
def test_fix_rules(field: str, raw: str, expected: str) -> None:
    [athlete], issues = run(replace(MAYA, **{field: raw}))
    assert getattr(athlete, field) == expected
    assert [issue.level for issue in issues] == ["FIX"]


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("O'BRIEN", "O'Brien"), ("mcdonald", "McDonald"), ("DE LA CRUZ", "de la Cruz"),
     ("smith-jones", "Smith-Jones"), ("DeShawn", "DeShawn")],
)  # fmt: skip
def test_name_capitalization(raw: str, expected: str) -> None:
    assert check_name(raw, "Last name") == (expected, [])


def test_roster_roles_are_ignored() -> None:
    [athlete], issues = run(replace(MAYA, roster_roles=["Head Coach", ""]))
    assert athlete.roles == ["All ICA Athletes", "Women's Soccer"]
    assert levels(issues) == {("Role", "FIX")}


def test_duplicate_row_is_dropped_after_normalization() -> None:
    messy = replace(
        MAYA, row=3, first_name=" MAYA", dob="3/14/2006", sex="f", phone="8585550102", group="wsoc"
    )
    athletes, issues = run(MAYA, messy)
    assert len(athletes) == 1
    assert [(i.row, i.field, i.level) for i in issues] == [(3, "Row", "FIX")]

"""Tests for duplicate removal and missing-field detection."""

from dataclasses import replace

from onboard.clean.pipeline import clean_roster
from onboard.clean.validate import missing_fields, remove_duplicates
from onboard.models import Athlete

MAYA = Athlete(2, "Maya", "Chen", "Female", "2006-03-04", "mchen@example.edu", "Tennis")


def test_exact_and_messy_duplicates_are_removed() -> None:
    exact = replace(MAYA, row=3)
    messy = Athlete(4, " maya", "CHEN ", "f", "3/4/2006", "MChen@example.edu", "tennis")
    result = clean_roster([MAYA, exact, messy], ["Tennis"])
    assert result.athletes == [MAYA]
    assert [(c.row, c.reason) for c in result.changes] == [
        (3, "duplicate of row 2"),
        (4, "duplicate of row 2"),
    ]


def test_same_name_different_person_is_kept() -> None:
    other = replace(MAYA, row=3, dob="2007-09-09", email="maya.chen@example.edu")
    assert remove_duplicates([MAYA, other]) == ([MAYA, other], [])


def test_conflicting_rows_are_flagged_not_removed() -> None:
    other = replace(MAYA, row=3, sport="Golf")
    kept, [change] = remove_duplicates([MAYA, other])
    assert kept == [MAYA, other]
    assert (change.kind, change.reason) == ("flag", "possible duplicate of row 2")


def test_missing_fields() -> None:
    assert missing_fields(MAYA) == []
    assert missing_fields(replace(MAYA, dob="", email="")) == ["dob", "email"]

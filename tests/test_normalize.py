"""Tests for name, sex, date of birth and email normalization."""

from datetime import date

import pytest

from onboard.clean.normalize import (
    normalize_athlete,
    normalize_dob,
    normalize_email,
    normalize_name,
    normalize_sex,
)
from onboard.models import Athlete

TODAY = date(2026, 12, 1)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("M", "Male"), ("m", "Male"), ("Male", "Male"), ("f", "Female"), ("FEMALE", "Female"),
     ("", ""), ("X?", "")],
)  # fmt: skip
def test_sex(raw: str, expected: str) -> None:
    assert normalize_sex(raw)[0] == expected


@pytest.mark.parametrize("raw", ["3/4/2006", "2006-03-04", "03-04-06", "March 4, 2006"])
def test_dob_formats(raw: str) -> None:
    assert normalize_dob(raw, TODAY)[0] == "2006-03-04"


@pytest.mark.parametrize("raw", ["25/12/2005", "2/30/2006", "sometime", "2026-03-04"])
def test_bad_dob_is_blanked_with_a_reason(raw: str) -> None:
    value, reasons = normalize_dob(raw, TODAY)
    assert value == ""
    assert reasons


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("MARCUS", "Marcus"), ("O'BRIEN", "O'Brien"), ("mcdonald", "McDonald"),
     ("DeShawn", "DeShawn"), ("TJ", "TJ")],
)  # fmt: skip
def test_name_capitalization(raw: str, expected: str) -> None:
    assert normalize_name(raw)[0] == expected


def test_email() -> None:
    assert normalize_email("(JLee@Example.edu)")[0] == "jlee@example.edu"
    assert normalize_email("jlee@example") == ("", ["invalid email, left blank"])


def test_every_edit_is_logged_with_the_original_value() -> None:
    raw = Athlete(2, "  Maya ", "Chen", "f", "2006-03-04", "mchen@example.edu", "Tennis")
    athlete, changes = normalize_athlete(raw)
    assert (athlete.first_name, athlete.sex) == ("Maya", "Female")
    assert [(c.field, c.before, c.after) for c in changes] == [
        ("first_name", "  Maya ", "Maya"),
        ("sex", "f", "Female"),
    ]

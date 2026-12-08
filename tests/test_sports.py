"""Tests for fuzzy sport matching."""

import pytest

from onboard.clean.sports import match_athlete_sport, match_sport
from onboard.files import read_sports
from onboard.models import Athlete

SPORTS = read_sports()


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("basball", "Baseball"), ("softbal", "Softball"), ("womens bball", "Women's Basketball"),
     ("Mens soccer", "Men's Soccer"), ("womens socer", "Women's Soccer"),
     ("Track and Field", "Track & Field")],
)  # fmt: skip
def test_typos_match(raw: str, expected: str) -> None:
    assert match_sport(raw, SPORTS)[0] == expected


def test_team_comes_from_sex_only_when_known() -> None:
    assert match_sport("vball", SPORTS, "Male")[0] == "Men's Volleyball"
    assert match_sport("vball", SPORTS, "Female")[0] == "Women's Volleyball"
    assert match_sport("vball", SPORTS)[0] is None


@pytest.mark.parametrize("raw", ["Ultimate Frisbee", "football"])
def test_unrecognized_sport_is_kept_and_flagged(raw: str) -> None:
    athlete, [change] = match_athlete_sport(Athlete(2, "Liam", "Walsh", sport=raw), SPORTS)
    assert athlete.sport == raw
    assert (change.kind, change.reason) == ("flag", "unrecognized sport")


def test_near_tie_is_not_guessed() -> None:
    assert match_sport("baskball", SPORTS, "Male")[0] is None

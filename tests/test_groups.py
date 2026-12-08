"""Tests for each lookup_order step in ams_group_aliases.json."""

from dataclasses import replace

import pytest

from onboard.ams_groups import load_tables
from onboard.clean.groups import normalize_alias, resolve_group

TABLES = load_tables()


@pytest.mark.parametrize("group", TABLES.roles)
def test_canonical_names_resolve_to_themselves(group: str) -> None:
    assert resolve_group(group, "", TABLES).group == group


def test_normalize_alias() -> None:
    assert normalize_alias(" Men’s  Sprints & Jumps_Current ") == "mens sprints and jumps"
    assert normalize_alias("W. Water-Polo") == "w water polo"


@pytest.mark.parametrize("value", ["track", "Track & Field", "multis", "bb"])
def test_step_1_ambiguous_is_never_resolved(value: str) -> None:
    match = resolve_group(value, "Male", TABLES)
    assert (match.group, match.problem) == ("", "ambiguous")
    assert match.reason == TABLES.ambiguous[normalize_alias(value)]


def test_step_1_wins_over_exact() -> None:
    tables = replace(TABLES, exact={**TABLES.exact, "bb": "Baseball_Current"})
    assert resolve_group("bb", "Male", tables).problem == "ambiguous"


@pytest.mark.parametrize(
    ("value", "group"),
    [("MBB", "Men's Basketball_Current"), ("wsoc", "Women's Soccer_Current"),
     ("Men’s Basketball_Current", "Men's Basketball_Current")],
)  # fmt: skip
def test_step_2_exact(value: str, group: str) -> None:
    match = resolve_group(value, "", TABLES)
    assert (match.group, match.method) == (group, "exact")


@pytest.mark.parametrize("value", ["bball w", "ladies bball", "basketball women"])
def test_step_3_gender_token_in_either_order(value: str) -> None:
    match = resolve_group(value, "", TABLES)
    assert (match.group, match.method) == ("Women's Basketball_Current", "gender token")


def test_step_4_needs_gender_uses_sex() -> None:
    assert resolve_group("hoops", "Male", TABLES).group == "Men's Basketball_Current"
    assert resolve_group("hoops", "Female", TABLES).group == "Women's Basketball_Current"
    assert resolve_group("hoops", "", TABLES).problem == "needs_sex"


@pytest.mark.parametrize(
    ("value", "group"),
    [("basball", "Baseball_Current"), ("womens socer", "Women's Soccer_Current"),
     ("mens socer", "Men's Soccer_Current")],
)  # fmt: skip
def test_step_5_fuzzy(value: str, group: str) -> None:
    match = resolve_group(value, "", TABLES)
    assert (match.group, match.method) == (group, "fuzzy")
    assert match.confidence >= 0.85


@pytest.mark.parametrize(
    ("value", "problem"),
    [("Ultimate Frisbee", "unknown"), ("football", "unknown"), ("baskball", "unknown"),
     ("javelins", "track"), ("sprnts", "track"), ("concusion", "medical"), ("trak", "ambiguous"),
     ("socer", "needs_sex")],
)  # fmt: skip
def test_step_5_unsafe_guesses_are_refused(value: str, problem: str) -> None:
    sex = "" if problem == "needs_sex" else "Male"
    match = resolve_group(value, sex, TABLES)
    assert (match.group, match.problem) == ("", problem)

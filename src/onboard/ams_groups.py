"""Load the AMS group, role and alias tables that ship with the package."""

import json
from dataclasses import dataclass
from importlib.resources import files


@dataclass(frozen=True)
class GroupTables:
    """Contents of ams_group_roles.json and ams_group_aliases.json."""

    roles: dict[str, list[str]]  # leaf group -> its roles, in order
    excluded: list[str]
    parents: list[str]
    exact: dict[str, str]
    needs_gender: dict[str, dict[str, str]]
    ambiguous: dict[str, str]  # alias -> why it can't be resolved
    gender_tokens: dict[str, str]  # "womens" -> "F"


def load_tables() -> GroupTables:
    data = files("onboard") / "data"
    groups = json.loads((data / "ams_group_roles.json").read_text(encoding="utf-8"))
    aliases = json.loads((data / "ams_group_aliases.json").read_text(encoding="utf-8"))
    return GroupTables(
        roles=groups["groups"],
        excluded=groups["_meta"]["excluded_groups"],
        parents=groups["_meta"]["non_assignable_parents"],
        exact=aliases["exact"],
        needs_gender=aliases["needs_gender"],
        ambiguous=aliases["ambiguous"],
        gender_tokens={
            token: gender
            for gender, tokens in aliases["_meta"]["gender_tokens"].items()
            for token in tokens
        },
    )

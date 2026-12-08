"""Resolve what a coach typed ("bball w") to an AMS leaf group.

Follows `lookup_order` in ams_group_aliases.json.
"""

import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from onboard.ams_groups import GroupTables

FUZZY_CUTOFF = 0.85
# If two different groups score this close together, the match is a coin flip.
# "baseball" and "basketball" are 0.89 similar, so this matters.
FUZZY_MARGIN = 0.05


@dataclass(frozen=True)
class Match:
    """A resolved `group`, or the `problem` that stopped it from resolving.

    Problems: ambiguous, medical, needs_sex, parent, track, unknown.
    """

    group: str = ""
    method: str = ""  # exact, gender token, sex or fuzzy
    confidence: float = 1.0
    problem: str = ""
    reason: str = ""


def normalize_alias(text: str) -> str:
    """Apply the `normalize_before_lookup` steps from ams_group_aliases.json."""
    text = text.lower().replace("&", " and ")
    text = re.sub(r"['‘’.]", "", text)
    text = re.sub(r"[-_/,()]", " ", text)
    return " ".join(word for word in text.split() if word != "current")


def group_gender(group: str) -> str:
    """Return "M" or "F" for a Men's or Women's group, or "" for a shared one."""
    return {"Men's": "M", "Women's": "F"}.get(group.split(" ")[0], "")


def _split_gender(text: str, tables: GroupTables) -> tuple[str, str]:
    """Split a leading or trailing gender token: "bball w" -> ("F", "bball")."""
    words = text.split()
    if len(words) > 1:
        if words[0] in tables.gender_tokens:
            return tables.gender_tokens[words[0]], " ".join(words[1:])
        if words[-1] in tables.gender_tokens:
            return tables.gender_tokens[words[-1]], " ".join(words[:-1])
    return "", text


def _ambiguous(alias: str, tables: GroupTables) -> Match:
    medical = {normalize_alias(group).replace(" ", "") for group in tables.excluded}
    problem = "medical" if alias.replace(" ", "") in medical else "ambiguous"
    return Match(problem=problem, reason=tables.ambiguous[alias])


def _accept(match: Match, tables: GroupTables) -> Match:
    """Final safety check: only leaf groups that the tool may assign get through."""
    if match.group in tables.excluded:
        return Match(problem="medical", reason="Medical-status group. Assigned by hand only.")
    if match.group in tables.parents:
        return Match(problem="parent", reason=f"{match.group} is a parent group.")
    return match if match.group in tables.roles else Match(problem="unknown")


def _fuzzy(text: str, sex: str, tables: GroupTables) -> Match:
    """Guess the closest alias, refusing anything risky.

    The gender token is compared exactly and never fuzzy-matched, because
    "mens soccer" and "womens soccer" are nearly the same string.
    """
    token, base = _split_gender(text, tables)
    scored: list[tuple[float, str, tuple[str, ...]]] = []
    for alias in [*tables.ambiguous, *tables.exact, *tables.needs_gender]:
        alias_token, _ = _split_gender(alias, tables)
        if token and alias_token and alias_token != token:
            continue
        score = SequenceMatcher(None, text if alias_token else base, alias, autojunk=False).ratio()
        if alias in tables.ambiguous:
            outcome = ("", tables.ambiguous[alias])
        elif alias in tables.exact:
            outcome = (tables.exact[alias],)
        else:
            options = tables.needs_gender[alias]
            gender = token or sex
            outcome = (options[gender],) if gender else tuple(options.values())
        scored.append((score, alias, outcome))

    score, alias, outcome = max(scored, key=lambda item: item[0])
    runner_up = max((item[0] for item in scored if item[2] != outcome), default=0.0)
    if score < FUZZY_CUTOFF:
        return Match(problem="unknown")
    if alias in tables.ambiguous:
        return _ambiguous(alias, tables)
    # Track & Field leaves sit under the non-assignable parents and share their names.
    if any(group.endswith(parent) for group in outcome for parent in tables.parents):
        return Match(problem="track", reason="Event group is too uncertain to guess.")
    if score - runner_up < FUZZY_MARGIN:
        return Match(problem="unknown", reason="Too close between two groups.")
    if len(outcome) > 1:
        return Match(problem="needs_sex")
    if token and group_gender(outcome[0]) not in ("", token):
        return Match(problem="unknown")
    return _accept(Match(outcome[0], "fuzzy", score), tables)


def resolve_group(value: str, sex: str, tables: GroupTables) -> Match:
    """Resolve a roster value. `sex` is "Male", "Female" or "" when not known."""
    text = normalize_alias(value)
    gender = {"Male": "M", "Female": "F"}.get(sex, "")
    if not text:
        return Match(problem="unknown")
    if text in tables.ambiguous:
        return _ambiguous(text, tables)
    if text in tables.exact:
        return _accept(Match(tables.exact[text], "exact"), tables)
    token, base = _split_gender(text, tables)
    if token and base in tables.needs_gender:
        return _accept(Match(tables.needs_gender[base][token], "gender token"), tables)
    if text in tables.needs_gender:
        if not gender:
            return Match(problem="needs_sex")
        return _accept(Match(tables.needs_gender[text][gender], "sex"), tables)
    return _fuzzy(text, gender, tables)

"""Fuzzy-match messy sport names to a canonical list.

The men's/women's part is compared exactly and only the sport itself is
fuzzy-matched, because "mens soccer" and "womens soccer" are too similar to
tell apart by score.
"""

import re
from dataclasses import replace

from rapidfuzz import fuzz, process

from onboard.models import Athlete, Change

SCORE_CUTOFF = 80
# If two different sports score this close together, the match is a coin flip.
TIE_MARGIN = 5

SEX_WORDS = {
    "m": "Male", "men": "Male", "mens": "Male", "male": "Male", "boys": "Male",
    "w": "Female", "women": "Female", "womens": "Female", "womans": "Female",
    "female": "Female", "girls": "Female",
}  # fmt: skip
NICKNAMES = {
    "bball": "basketball",
    "hoops": "basketball",
    "vball": "volleyball",
    "polo": "water polo",
    "wopo": "water polo",
    "track": "track and field",
    "xc": "cross country",
    "x country": "cross country",
    "swim": "swimming and diving",
    "swimming": "swimming and diving",
    "diving": "swimming and diving",
    "crew": "rowing",
}


def split_sport(text: str) -> tuple[str | None, str]:
    """Split "Women's Soccer" into ("Female", "soccer")."""
    text = re.sub(r"['’‘`]", "", text.lower()).replace("&", " and ")
    words = re.sub(r"[^\w]+", " ", text).split()
    sex = next((SEX_WORDS[word] for word in words if word in SEX_WORDS), None)
    return sex, " ".join(word for word in words if word not in SEX_WORDS)


def match_sport(
    value: str, sports: list[str], sex: str = "", cutoff: float = SCORE_CUTOFF
) -> tuple[str | None, str]:
    """Return (canonical sport, reason), or (None, reason) when there is no safe match.

    `sex` is the athlete's sex, used only when the text does not say men's or women's.
    """
    if value in sports:
        return value, ""

    by_base: dict[str, dict[str | None, str]] = {}
    for sport in sports:
        sport_sex, base = split_sport(sport)
        by_base.setdefault(base, {})[sport_sex] = sport

    team_sex, base = split_sport(value)
    if base not in by_base:
        base = NICKNAMES.get(base, base)
    ranked = process.extract(base, list(by_base), scorer=fuzz.ratio, score_cutoff=cutoff, limit=2)
    if not base or not ranked:
        return None, "unrecognized sport"
    if len(ranked) == 2 and ranked[0][1] < 100 and ranked[0][1] - ranked[1][1] < TIE_MARGIN:
        return None, f"unrecognized sport (could be {ranked[0][0]} or {ranked[1][0]})"

    teams = by_base[ranked[0][0]]
    if team_sex in teams:
        return teams[team_sex], "matched sport name"
    if None in teams:
        return teams[None], "matched sport name"
    if team_sex is None and sex in teams:
        return teams[sex], "matched sport name (team chosen from athlete's sex)"
    return None, f"unrecognized sport (could be {' or '.join(teams.values())})"


def match_athlete_sport(athlete: Athlete, sports: list[str]) -> tuple[Athlete, list[Change]]:
    """Replace the athlete's sport with its canonical name, or flag it unchanged."""
    before = athlete.sport
    if not before:
        return athlete, []
    match, reason = match_sport(before, sports, athlete.sex)
    if match == before:
        return athlete, []
    kind = "edit" if match else "flag"
    after = match or before
    change = Change(athlete.row, athlete.label, "sport", before, after, reason, kind)
    return replace(athlete, sport=after), [change]

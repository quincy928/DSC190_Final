"""Run every cleaning step over a roster."""

from dataclasses import dataclass, replace

from onboard.clean.normalize import normalize_athlete
from onboard.clean.sports import match_athlete_sport
from onboard.clean.validate import missing_fields, remove_duplicates
from onboard.models import FIELD_LABELS, Athlete, Change


@dataclass
class CleanResult:
    athletes: list[Athlete]
    changes: list[Change]

    def of_kind(self, kind: str) -> list[Change]:
        return [change for change in self.changes if change.kind == kind]

    @property
    def incomplete(self) -> list[tuple[Athlete, list[str]]]:
        """Athletes with missing required fields, paired with those field names."""
        pairs = [(athlete, missing_fields(athlete)) for athlete in self.athletes]
        return [(athlete, missing) for athlete, missing in pairs if missing]


def _merge_sport_changes(changes: list[Change]) -> list[Change]:
    """Combine a whitespace fix and a sport match into one log entry per field."""
    merged: dict[str, Change] = {}
    for change in changes:
        first = merged.get(change.field)
        if first:
            reason = f"{first.reason}, {change.reason}"
            change = replace(change, before=first.before, reason=reason)
        merged[change.field] = change
    return list(merged.values())


def clean_roster(raw: list[Athlete], sports: list[str]) -> CleanResult:
    """Normalize, match sports and remove duplicates, logging every change."""
    athletes: list[Athlete] = []
    changes: list[Change] = []
    for entry in raw:
        if not any(getattr(entry, field).strip() for field in FIELD_LABELS):
            continue  # blank spreadsheet row
        athlete, edits = normalize_athlete(entry)
        athlete, sport_edits = match_athlete_sport(athlete, sports)
        athletes.append(athlete)
        changes += _merge_sport_changes(edits + sport_edits)

    athletes, duplicate_changes = remove_duplicates(athletes)
    # Edits to a removed row never reach the output, so only its removal is logged.
    kept_rows = {athlete.row for athlete in athletes}
    changes = [change for change in changes if change.row in kept_rows] + duplicate_changes
    return CleanResult(athletes, sorted(changes, key=lambda change: change.row))

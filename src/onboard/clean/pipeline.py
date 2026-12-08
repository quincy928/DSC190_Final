"""Run every cleaning step over a roster."""

from dataclasses import dataclass, replace

from onboard.ams_groups import GroupTables
from onboard.clean.groups import resolve_group
from onboard.clean.normalize import normalize_athlete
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


def _merge_changes(changes: list[Change]) -> list[Change]:
    """Combine a whitespace fix and a group match into one log entry per field."""
    merged: dict[str, Change] = {}
    for change in changes:
        first = merged.get(change.field)
        if first:
            reason = f"{first.reason}, {change.reason}"
            change = replace(change, before=first.before, reason=reason)
        merged[change.field] = change
    return list(merged.values())


def _match_group(athlete: Athlete, tables: GroupTables) -> tuple[Athlete, list[Change]]:
    """Replace the athlete's group with its AMS leaf group, or flag it unchanged."""
    before = athlete.group
    if not before:
        return athlete, []
    match = resolve_group(before, athlete.sex, tables)
    if match.group == before:
        return athlete, []
    after = match.group or before
    reason = f"resolved group ({match.method})" if match.group else f"group not resolved: {match.problem}"
    kind = "edit" if match.group else "flag"
    change = Change(athlete.row, athlete.label, "group", before, after, reason, kind)
    return replace(athlete, group=after), [change]


def clean_roster(raw: list[Athlete], tables: GroupTables) -> CleanResult:
    """Normalize, resolve groups and remove duplicates, logging every change."""
    athletes: list[Athlete] = []
    changes: list[Change] = []
    for entry in raw:
        if not any(getattr(entry, field).strip() for field in FIELD_LABELS):
            continue  # blank spreadsheet row
        athlete, edits = normalize_athlete(entry)
        athlete, group_edits = _match_group(athlete, tables)
        athletes.append(athlete)
        changes += _merge_changes(edits + group_edits)

    athletes, duplicate_changes = remove_duplicates(athletes)
    # Edits to a removed row never reach the output, so only its removal is logged.
    kept_rows = {athlete.row for athlete in athletes}
    changes = [change for change in changes if change.row in kept_rows] + duplicate_changes
    return CleanResult(athletes, sorted(changes, key=lambda change: change.row))

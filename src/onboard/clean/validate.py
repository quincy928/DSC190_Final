"""Remove duplicate rows and find missing required fields."""

from onboard.models import FIELD_LABELS, Athlete, Change


def remove_duplicates(athletes: list[Athlete]) -> tuple[list[Athlete], list[Change]]:
    """Drop rows that match an earlier row on every field, ignoring case.

    Rows that only look related (same email, or same name and date of birth)
    are kept and flagged, since a person should decide which one is right.
    """
    kept: list[Athlete] = []
    changes: list[Change] = []
    seen: dict[tuple[str, ...], int] = {}
    people: dict[tuple[str, ...], int] = {}
    for athlete in athletes:
        values = tuple(getattr(athlete, field).casefold() for field in FIELD_LABELS)
        if values in seen:
            reason = f"duplicate of row {seen[values]}"
            changes.append(
                Change(athlete.row, athlete.label, "row", athlete.label, "", reason, "duplicate")
            )
            continue
        seen[values] = athlete.row
        kept.append(athlete)

        keys = []
        if athlete.email:
            keys.append((athlete.email,))
        if athlete.dob:
            keys.append((athlete.label.casefold(), athlete.dob))
        match = next((people[key] for key in keys if key in people), None)
        if match is not None:
            reason = f"possible duplicate of row {match}"
            changes.append(
                Change(athlete.row, athlete.label, "row", athlete.label, athlete.label, reason, "flag")
            )
        for key in keys:
            people.setdefault(key, athlete.row)
    return kept, changes


def missing_fields(athlete: Athlete) -> list[str]:
    """Return the names of required fields that are blank."""
    return [field for field in FIELD_LABELS if not getattr(athlete, field)]

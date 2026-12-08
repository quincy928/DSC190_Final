"""Write the coach email draft and the terminal summary."""

from onboard.clean.pipeline import CleanResult
from onboard.models import FIELD_LABELS, Change

# How each kind of fix is described to a coach: (fields, singular, plural).
FIX_GROUPS = [
    ({"sport"}, "sport name", "sport names"),
    ({"first_name", "last_name"}, "name", "names"),
    ({"dob"}, "date of birth", "dates of birth"),
    ({"sex"}, "sex entry", "sex entries"),
    ({"email"}, "email", "emails"),
]


def _count(number: int, singular: str, plural: str | None = None) -> str:
    return f"{number} {singular if number == 1 else plural or singular + 's'}"


def _fix_lines(result: CleanResult) -> list[str]:
    lines = []
    # A value that was blanked out is not a fix; it shows up as missing instead.
    edits = [change for change in result.of_kind("edit") if change.after]
    for fields, singular, plural in FIX_GROUPS:
        fixes = [change for change in edits if change.field in fields]
        if fixes:
            # Skip whitespace-only fixes as examples: "Maya" is now "Maya" looks odd.
            shown = next((fix for fix in fixes if fix.before.strip() != fix.after), None)
            example = f'"{shown.before.strip()}" is now "{shown.after}"' if shown else "extra spaces"
            lines.append(f"- Tidied up {_count(len(fixes), singular, plural)} ({example})")
    duplicates = len(result.of_kind("duplicate"))
    if duplicates:
        lines.append(f"- Removed {_count(duplicates, 'duplicate row')}")
    return lines


def _missing_lines(result: CleanResult) -> list[str]:
    rejected = {
        (change.row, change.field): change.before.strip()
        for change in result.of_kind("edit")
        if not change.after and "placeholder" not in change.reason
    }
    lines = []
    for athlete, missing in result.incomplete:
        labels = []
        for field in missing:
            label = FIELD_LABELS[field]
            if (athlete.row, field) in rejected:
                label += f' ("{rejected[athlete.row, field]}" doesn\'t look right)'
            labels.append(label)
        lines.append(f"- {athlete.label}: missing {', '.join(labels)}")
    return lines


def _question(flag: Change) -> str:
    if flag.field == "sport":
        return f'- {flag.athlete}: which team is "{flag.after}"?'
    other = flag.reason.removeprefix("possible duplicate of ")
    return f"- {flag.athlete}: is row {flag.row} the same person as {other}?"


def draft_email(result: CleanResult) -> str:
    """Return a friendly plain-text reply to the coach who sent the roster."""
    total = _count(len(result.athletes), "athlete")
    parts = ["Hi Coach,", f"Thanks for sending the roster over! I got through {total}."]

    fixes = _fix_lines(result)
    if fixes:
        parts.append("\n".join(["Here's what I cleaned up:", *fixes]))
    missing = _missing_lines(result)
    if missing:
        parts.append("\n".join(["I still need a few things from you:", *missing]))
    flags = result.of_kind("flag")
    if flags:
        parts.append("\n".join(["Can you double-check these for me?", *map(_question, flags)]))

    if missing or flags:
        parts.append("Just reply here whenever you get a chance and I'll fill in the rest.")
    else:
        parts.append("Everything I need is there, so you're all set.")
    parts.append("Thanks!")
    return "\n\n".join(parts) + "\n"


def summary(result: CleanResult) -> str:
    """Return the short summary printed to the terminal."""
    rows = [
        ("Athletes processed", len(result.athletes)),
        ("Changes made", len(result.of_kind("edit"))),
        ("Athletes with missing fields", len(result.incomplete)),
        ("Duplicates removed", len(result.of_kind("duplicate"))),
        ("Flagged for review", len(result.of_kind("flag"))),
    ]
    return "\n".join(f"{label + ':':<30}{value:>4}" for label, value in rows)

"""Write the coach email and the terminal summary."""

from collections import Counter

from onboard.models import Athlete, Issue
from onboard.outputs import uploadable

# How each field's fixes are described to a coach: (singular, plural).
FIX_LABELS = {
    "First name": ("name", "names"),
    "Last name": ("name", "names"),
    "Email Address": ("email", "emails"),
    "Date of Birth": ("date of birth", "dates of birth"),
    "Sex": ("sex entry", "sex entries"),
    "Phone number": ("phone number", "phone numbers"),
    "Group": ("team name", "team names"),
}


def _count(number: int, singular: str, plural: str) -> str:
    return f"{number} {singular if number == 1 else plural}"


def _join(items: list[str]) -> str:
    return " and ".join(filter(None, [", ".join(items[:-1]), items[-1]]))


def _fix_summary(issues: list[Issue]) -> str:
    fixes = [issue for issue in issues if issue.level == "FIX"]
    counts = Counter(FIX_LABELS[fix.field] for fix in fixes if fix.field in FIX_LABELS)
    duplicates = sum(fix.field == "Row" for fix in fixes)
    sentences = []
    if counts:
        tidied = [_count(number, *labels) for labels, number in counts.items()]
        sentences.append(f"I tidied up {_join(tidied)} along the way.")
    if duplicates:
        rows = _count(duplicates, "duplicate row", "duplicate rows")
        sentences.append(f"I also dropped {rows}.")
    return " ".join(sentences)


def _sentence(note: str) -> str:
    note = note[0].upper() + note[1:]
    return note if note[-1] in ".?" else note + "."


def _notes(athletes: list[Athlete], issues: list[Issue]) -> list[str]:
    """Return one line per athlete with something to answer, errors before warnings."""
    lines = []
    for athlete in athletes:
        mine = [issue for issue in issues if issue.row == athlete.row and issue.coach_note]
        mine.sort(key=lambda issue: issue.level != "ERROR")
        if mine:
            lines.append(f"- {athlete.label}: " + " ".join(_sentence(issue.coach_note) for issue in mine))
    return lines


def coach_message(athletes: list[Athlete], issues: list[Issue], sender: str) -> str:
    """Return a friendly plain-text reply to the coach who sent the roster."""
    ready = uploadable(athletes, issues)
    blocked = [athlete for athlete in athletes if athlete not in ready]
    total = _count(len(athletes), "athlete", "athletes")
    verb = "is" if len(ready) == 1 else "are"
    parts = [
        "Hi Coach,",
        f"Thanks for sending the roster over! I went through {total} and {len(ready)} {verb} "
        "ready to upload.",
        _fix_summary(issues),
    ]
    needed, to_check = _notes(blocked, issues), _notes(ready, issues)
    if needed:
        parts.append("\n".join(["I can't add these athletes until I hear back from you:", *needed]))
    if to_check:
        parts.append("\n".join(["These are good to go, but can you help me with a few details?", *to_check]))
    unfinished = sum(issue.field == "Role" and issue.level == "WARNING" for issue in issues)
    if unfinished:
        parts.append(
            "Heads up: the Men's Cross Country role doesn't have data permissions in AMS yet. "
            f"That affects {_count(unfinished, 'athlete', 'athletes')}, and there's nothing you "
            "need to do."
        )
    if needed or to_check:
        parts.append("Just reply here whenever you get a chance.")
    parts.append(f"Thanks!\n{sender}")
    return "\n\n".join(part for part in parts if part) + "\n"


def summary(rows_in: int, athletes: list[Athlete], issues: list[Issue]) -> str:
    """Return the short summary printed to the terminal."""
    levels = Counter(issue.level for issue in issues)
    lines = [
        ("Rows in", rows_in),
        ("Uploadable", len(uploadable(athletes, issues))),
        ("Errors", levels["ERROR"]),
        ("Warnings", levels["WARNING"]),
        ("Fixes", levels["FIX"]),
    ]
    return "\n".join(f"{label + ':':<12}{value:>4}" for label, value in lines)

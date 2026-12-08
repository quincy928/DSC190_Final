"""Read coach rosters."""

import csv
import re
from pathlib import Path

from onboard.models import Athlete

# Accepted column headers in order of preference, compared with case, spaces and
# punctuation removed.
HEADERS = {
    "first_name": ("firstname", "first", "fname"),
    "last_name": ("lastname", "last", "lname", "surname"),
    "email": ("emailaddress", "emailadress", "email"),
    "dob": ("dateofbirth", "dob", "birthdate", "birthday"),
    "sex": ("sex", "gender"),
    "phone": ("phonenumber", "phone", "cellphone", "cell", "mobile"),
    "group": ("group", "sport", "team"),
}


def _read_rows(path: Path) -> list[list[str]]:
    try:
        text = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:  # older Excel exports
        text = path.read_text(encoding="cp1252")
    return list(csv.reader(text.splitlines(keepends=True)))


def _unique(header: list[str]) -> list[str]:
    """Number repeated column names so every cell of a row can be kept."""
    names: list[str] = []
    for name in header:
        unique, number = name, 2
        while unique in names:
            unique, number = f"{name} ({number})", number + 1
        names.append(unique)
    return names


def read_roster(path: Path) -> list[Athlete]:
    """Return the athletes in a roster CSV, skipping blank rows."""
    rows = _read_rows(path)
    header = _unique(rows[0]) if rows else []
    keys: dict[str, str] = {}
    for column in header:
        keys.setdefault(re.sub(r"[^a-z0-9]", "", column.lower()), column)
    columns = {
        field: next(keys[name] for name in names if name in keys)
        for field, names in HEADERS.items()
        if any(name in keys for name in names)
    }
    if "first_name" not in columns or "last_name" not in columns:
        raise ValueError("the header row needs First name and Last name columns")
    role_columns = [column for key, column in keys.items() if re.fullmatch(r"roles?\d*", key)]

    athletes = []
    for number, row in enumerate(rows[1:], start=2):  # the header is spreadsheet row 1
        if not any(cell.strip() for cell in row):
            continue
        if any(cell.strip() for cell in row[len(header) :]):
            raise ValueError(f"row {number} has more values than the header, check for extra commas")
        cells = row[: len(header)] + [""] * (len(header) - len(row))
        record = dict(zip(header, cells, strict=True))
        athletes.append(
            Athlete(
                row=number,
                roster_roles=[record[column] for column in role_columns],
                original=record,
                **{field: record[column] for field, column in columns.items()},
            )
        )
    return athletes

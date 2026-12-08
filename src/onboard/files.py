"""Read coach rosters."""

import re
from pathlib import Path

import pandas as pd

from onboard.models import Athlete

# Accepted column headers, compared with case, spaces and punctuation removed.
HEADERS = {
    "first_name": ("firstname", "first", "fname"),
    "last_name": ("lastname", "last", "lname", "surname"),
    "email": ("emailaddress", "emailadress", "email"),
    "dob": ("dateofbirth", "dob", "birthdate", "birthday"),
    "sex": ("sex", "gender"),
    "phone": ("phonenumber", "phone", "cellphone", "cell", "mobile"),
    "group": ("group", "sport", "team"),
}


def read_roster(path: Path) -> list[Athlete]:
    """Return the athletes in a roster CSV, skipping blank rows."""
    options = {"dtype": str, "keep_default_na": False, "skip_blank_lines": False}
    try:
        table = pd.read_csv(path, encoding="utf-8-sig", index_col=False, **options)
    except UnicodeDecodeError:  # older Excel exports
        table = pd.read_csv(path, encoding="cp1252", index_col=False, **options)
    table = table.fillna("")

    keys = {re.sub(r"[^a-z0-9]", "", column.lower()): column for column in table.columns}
    columns = {
        field: next(keys[name] for name in names if name in keys)
        for field, names in HEADERS.items()
        if any(name in keys for name in names)
    }
    if "first_name" not in columns or "last_name" not in columns:
        raise ValueError("the header row needs First name and Last name columns")
    role_columns = [column for key, column in keys.items() if re.fullmatch(r"roles?\d*", key)]
    return [
        Athlete(
            row=number,
            roster_roles=[record[column] for column in role_columns],
            original=record,
            **{field: record[column] for field, column in columns.items()},
        )
        for number, record in enumerate(table.to_dict("records"), start=2)
        if any(value.strip() for value in record.values())
    ]

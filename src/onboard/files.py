"""Read coach rosters and write the output CSV files."""

import re
from importlib.resources import files
from pathlib import Path

import pandas as pd

from onboard.accounts import AMS_COLUMNS, ams_rows
from onboard.clean.pipeline import CleanResult
from onboard.models import FIELD_LABELS, Athlete

# Accepted column headers, compared with case, spaces and punctuation removed.
HEADERS = {
    "first_name": {"firstname", "first", "fname"},
    "last_name": {"lastname", "last", "lname", "surname"},
    "sex": {"sex", "gender"},
    "dob": {"dob", "dateofbirth", "birthdate", "birthday"},
    "email": {"email", "emailaddress"},
    "sport": {"sport", "team"},
}
CHANGE_COLUMNS = ["row", "athlete", "field", "before", "after", "reason"]


def read_roster(path: Path) -> tuple[list[Athlete], list[str]]:
    """Return the athletes in a roster CSV and any column names that were ignored."""
    options = {"dtype": str, "keep_default_na": False, "skip_blank_lines": False}
    try:
        table = pd.read_csv(path, encoding="utf-8-sig", index_col=False, **options)
    except UnicodeDecodeError:  # older Excel exports
        table = pd.read_csv(path, encoding="cp1252", index_col=False, **options)
    table = table.fillna("")

    columns: dict[str, str] = {}
    ignored: list[str] = []
    for column in table.columns:
        key = re.sub(r"[^a-z]", "", column.lower())
        field = next((name for name, accepted in HEADERS.items() if key in accepted), None)
        if field and field not in columns:
            columns[field] = column
        else:
            ignored.append(column)
    absent = [FIELD_LABELS[name] for name in ("first_name", "last_name") if name not in columns]
    if absent:
        raise ValueError(f"no {' or '.join(absent)} column found in the header row")

    # Row numbers match the spreadsheet: the header is row 1.
    athletes = [
        Athlete(row=number, **{field: record[column] for field, column in columns.items()})
        for number, record in enumerate(table.to_dict("records"), start=2)
    ]
    return athletes, ignored


def read_sports(path: Path | None = None) -> list[str]:
    """Read one sport per line from `path`, or from the list shipped with the package."""
    source = path or files("onboard") / "data" / "sports.txt"
    lines = source.read_text(encoding="utf-8-sig").splitlines()
    sports = [line.strip() for line in lines if line.strip()]
    if not sports:
        raise ValueError("the sports list is empty")
    return sports


def write_outputs(result: CleanResult, email: str, out: Path) -> None:
    """Write the cleaned roster, AMS import, change log and email draft to `out`."""
    out.mkdir(parents=True, exist_ok=True)
    cleaned = pd.DataFrame(result.athletes, columns=["row", *FIELD_LABELS])[list(FIELD_LABELS)]
    changes = pd.DataFrame(result.changes, columns=[*CHANGE_COLUMNS, "kind"])[CHANGE_COLUMNS]
    ams = pd.DataFrame(ams_rows(result.athletes), columns=AMS_COLUMNS)
    # The BOM makes Excel show accented names correctly. The AMS file goes to an
    # importer instead, where a BOM could corrupt the first column name.
    cleaned.to_csv(out / "cleaned_roster.csv", index=False, encoding="utf-8-sig")
    changes.to_csv(out / "changes.csv", index=False, encoding="utf-8-sig")
    ams.to_csv(out / "ams_import.csv", index=False, encoding="utf-8")
    (out / "email_draft.txt").write_text(email, encoding="utf-8")

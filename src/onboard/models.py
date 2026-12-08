"""Data models shared by the cleaning, export and reporting code."""

from dataclasses import dataclass

# Roster fields, in output order, with the wording used when talking to a coach.
FIELD_LABELS = {
    "first_name": "first name",
    "last_name": "last name",
    "sex": "sex",
    "dob": "date of birth",
    "email": "email",
    "sport": "sport",
}


@dataclass
class Athlete:
    """One roster line. `row` is its row number in the coach's spreadsheet."""

    row: int
    first_name: str = ""
    last_name: str = ""
    sex: str = ""
    dob: str = ""
    email: str = ""
    sport: str = ""

    @property
    def label(self) -> str:
        return f"{self.first_name} {self.last_name}".strip() or f"Row {self.row}"


@dataclass(frozen=True)
class Change:
    """One line of changes.csv.

    `kind` is "edit" (value changed), "flag" (value kept, needs a human) or
    "duplicate" (row removed). It is used for counting and is not exported.
    """

    row: int
    athlete: str
    field: str
    before: str
    after: str
    reason: str
    kind: str = "edit"

"""The data passed between the read, clean and write stages."""

from dataclasses import dataclass, field


@dataclass
class Athlete:
    """One roster row. `row` is its row number in the coach's spreadsheet."""

    row: int
    first_name: str = ""
    last_name: str = ""
    email: str = ""
    dob: str = ""
    sex: str = ""
    phone: str = ""
    group: str = ""
    roles: list[str] = field(default_factory=list)  # always derived from group
    roster_roles: list[str] = field(default_factory=list)  # what the coach typed; ignored
    original: dict[str, str] = field(default_factory=dict)  # the untouched input row

    @property
    def label(self) -> str:
        return f"{self.first_name} {self.last_name}".strip() or f"Row {self.row}"


@dataclass(frozen=True)
class Issue:
    """One result of a validation check (see docs/VALIDATION_RULES.md).

    `coach_note` is the same point worded for the coach. It is used in the
    email and is not exported to issues.csv.
    """

    field: str
    level: str  # ERROR, WARNING or FIX
    message: str
    suggested_fix: str = ""
    coach_note: str = ""
    row: int = 0
    athlete: str = ""

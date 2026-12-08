"""Export cleaned athletes."""

import csv
from pathlib import Path
from typing import Protocol

from onboard.models import Athlete, Issue

ROLE_COLUMNS = ["Role", "Role2", "Role3", "Role4"]
CLEANED_COLUMNS = [
    "First name", "Last name", "Email Address", "Date of Birth", "Sex", "Phone number", "Group",
    *ROLE_COLUMNS,
]  # fmt: skip
ISSUE_COLUMNS = ["row", "athlete", "field", "level", "message", "suggested_fix"]


class Exporter(Protocol):
    """Sends validated athletes somewhere.

    A future AmsExporter could implement this by wrapping
    teamworksams.create_user, generating usernames and passwords itself.
    """

    def export(self, athletes: list[Athlete], issues: list[Issue], out_dir: Path) -> None: ...


def uploadable(athletes: list[Athlete], issues: list[Issue]) -> list[Athlete]:
    """Return the athletes that have no ERROR."""
    failed = {issue.row for issue in issues if issue.level == "ERROR"}
    return [athlete for athlete in athletes if athlete.row not in failed]


def _write_csv(path: Path, header: list[str], rows: list[list[str]], encoding: str) -> None:
    with path.open("w", newline="", encoding=encoding) as file:
        csv.writer(file).writerows([header, *rows])


class CsvExporter:
    """Writes cleaned.csv, needs_review.csv and, when there are issues, issues.csv."""

    def export(self, athletes: list[Athlete], issues: list[Issue], out_dir: Path) -> None:
        out_dir.mkdir(parents=True, exist_ok=True)
        cleaned = [
            [a.first_name, a.last_name, a.email, a.dob, a.sex, a.phone, a.group]
            + a.roles
            + [""] * (len(ROLE_COLUMNS) - len(a.roles))
            for a in uploadable(athletes, issues)
        ]
        # No BOM here: it could corrupt the first column name in the AMS importer.
        _write_csv(out_dir / "cleaned.csv", CLEANED_COLUMNS, cleaned, "utf-8")

        # The other two are for people, and the BOM makes Excel show accents correctly.
        errors: dict[int, list[str]] = {}
        for issue in issues:
            if issue.level == "ERROR":
                errors.setdefault(issue.row, []).append(issue.message)
        header = list(athletes[0].original) if athletes else []
        review = [
            [*a.original.values(), "; ".join(errors[a.row])] for a in athletes if a.row in errors
        ]
        _write_csv(out_dir / "needs_review.csv", [*header, "errors"], review, "utf-8-sig")

        issues_path = out_dir / "issues.csv"
        if issues:
            rows = [[str(getattr(issue, column)) for column in ISSUE_COLUMNS] for issue in issues]
            _write_csv(issues_path, ISSUE_COLUMNS, rows, "utf-8-sig")
        else:
            issues_path.unlink(missing_ok=True)  # left over from an earlier run

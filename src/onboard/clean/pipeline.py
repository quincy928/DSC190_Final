"""Validate a roster: run every check, then look for duplicates across rows."""

from collections.abc import Callable
from dataclasses import replace
from datetime import date

from onboard.ams_groups import GroupTables
from onboard.clean import normalize
from onboard.clean.groups import group_gender, normalize_alias, resolve_group
from onboard.models import Athlete, Issue

UNFINISHED_ROLE_GROUP = "Men's Cross Country_Current"


def _group_problem(value: str, problem: str, reason: str) -> Issue:
    """Describe why a group could not be resolved."""
    message = f'"{value}" did not resolve to a group'
    if reason:
        message += f": {reason}"
    if problem == "medical":
        fix = "Medical-status groups are assigned by hand; ask the coach for the athlete's sport"
        note = "which team are they on?"
    elif problem == "ambiguous":
        fix = f"Ask the coach. {reason}"
        # The "pick one by hand" part of a reason is for staff.
        note = f'which team or event group is "{value}"? {reason.split(" Pick ")[0]}'
    elif problem == "track":
        fix = "Ask the coach for the event group"
        note = f'which event group is "{value}": sprints/jumps, throws or distance?'
    elif problem == "parent":
        fix = "Pick the Men's/Women's leaf group"
        note = f'is "{value}" the men\'s or women\'s group?'
    else:
        fix = "Ask the coach for the athlete's sport"
        note = f'which team is "{value}"?'
    return Issue("Group", "ERROR", message, fix, note)


def check_group(value: str, sex: str, tables: GroupTables) -> tuple[str, list[Issue]]:
    """Resolve a group. Unresolved values come back unchanged with an ERROR."""
    if not value:
        fix = "Ask the coach for the athlete's sport"
        return "", [Issue("Group", "ERROR", "Group is blank", fix, "which team are they on?")]
    match = resolve_group(value, sex, tables)
    if match.problem == "needs_sex":
        issue = Issue(
            "Group", "ERROR", f'"{value}" has men\'s and women\'s groups, so it needs Sex to resolve',
            "Ask the coach for the athlete's sex",
        )  # fmt: skip
        return value, [issue]  # the Sex error already carries the coach note
    if not match.group:
        return value, [_group_problem(value, match.problem, match.reason)]

    group, issues = match.group, []
    if match.method == "fuzzy":
        guess = f"{group} ({match.confidence:.0%} match)"
        issue = Issue(
            "Group", "WARNING", f'"{value}" is not a known name, best guess is {guess}',
            f"Ask the coach to confirm {group.removesuffix('_Current')}",
            f'I read "{value}" as {group.removesuffix("_Current")}, is that right?',
        )  # fmt: skip
        issues.append(issue)
    expected = {"M": "Male", "F": "Female"}.get(group_gender(group))
    if expected and sex and sex != expected:
        issue = Issue(
            "Sex", "ERROR", f"Sex is {sex} but the group is {group}",
            "Confirm with the coach which is correct",
            f'sex says {sex} but the team says "{value}", which one is right?',
        )  # fmt: skip
        issues.append(issue)
    if group == UNFINISHED_ROLE_GROUP:
        issue = Issue(
            "Role", "WARNING", "The \"Men's Cross Country\" role has no data permissions yet",
            "Add data permissions to the role in AMS",
        )  # fmt: skip
        issues.append(issue)
    return group, issues


def clean_athlete(raw: Athlete, tables: GroupTables, today: date) -> tuple[Athlete, list[Issue]]:
    """Run every single-row check on one athlete."""
    issues: list[Issue] = []

    def run(field: str, value: str, check: Callable[[str], normalize.Result]) -> str:
        trimmed = normalize.trim(value)
        is_name = field in ("First name", "Last name")
        if not is_name and trimmed.lower() in normalize.PLACEHOLDERS:
            trimmed = ""
        cleaned, found = check(trimmed)
        # A failed check, a fuzzy guess or a more specific FIX already says what happened.
        explained = any(
            issue.field == field and (issue.level != "WARNING" or field == "Group")
            for issue in found
        )
        if cleaned and cleaned != value and not explained:
            issues.append(Issue(field, "FIX", f'Changed "{value}" to "{cleaned}"'))
        elif value.strip() and not trimmed:
            issues.append(Issue(field, "FIX", f'Treated "{value}" as blank'))
        issues.extend(found)
        return cleaned

    first = run("First name", raw.first_name, lambda v: normalize.check_name(v, "First name"))
    last = run("Last name", raw.last_name, lambda v: normalize.check_name(v, "Last name"))
    email = run("Email Address", raw.email, normalize.check_email)
    dob = run("Date of Birth", raw.dob, lambda v: normalize.check_dob(v, today))
    sex = run("Sex", raw.sex, normalize.check_sex)
    phone = run("Phone number", raw.phone, normalize.check_phone)
    known_sex = sex if sex in ("Male", "Female") else ""
    group = run("Group", raw.group, lambda v: check_group(v, known_sex, tables))
    if any(role.strip() for role in raw.roster_roles):
        typed = ", ".join(role.strip() for role in raw.roster_roles if role.strip())
        issues.append(Issue("Role", "FIX", f'Ignored "{typed}"; roles come from the group'))

    athlete = replace(
        raw, first_name=first, last_name=last, email=email, dob=dob, sex=sex, phone=phone,
        group=group, roles=list(tables.roles.get(group, [])),
    )  # fmt: skip
    return athlete, [replace(issue, row=raw.row, athlete=athlete.label) for issue in issues]


def _duplicate_key(athlete: Athlete) -> tuple[str, ...]:
    values = (
        athlete.first_name, athlete.last_name, athlete.email, athlete.dob, athlete.sex,
        athlete.phone, normalize_alias(athlete.group),
    )  # fmt: skip
    return tuple(value.casefold() for value in values)


def clean_roster(
    raw: list[Athlete], tables: GroupTables, today: date | None = None
) -> tuple[list[Athlete], list[Issue]]:
    """Return the cleaned athletes, without exact duplicates, and every issue found.

    Athletes with an ERROR are still returned; exporters leave them out.
    """
    today = today or date.today()
    athletes: list[Athlete] = []
    issues: list[Issue] = []
    rows: dict[tuple[str, ...], int] = {}
    emails: dict[str, int] = {}
    people: dict[tuple[str, ...], Athlete] = {}
    for entry in raw:
        athlete, found = clean_athlete(entry, tables, today)

        def add(field: str, level: str, message: str, fix: str = "", note: str = "") -> None:
            found.append(Issue(field, level, message, fix, note, athlete.row, athlete.label))

        first_row = rows.setdefault(_duplicate_key(athlete), athlete.row)
        if first_row != athlete.row:
            # The row is dropped, so its other issues no longer matter.
            found = []
            add("Row", "FIX", f"Dropped exact duplicate of row {first_row}")
            issues += found
            continue

        bad_email = any(i.field == "Email Address" and i.level == "ERROR" for i in found)
        if not bad_email:
            first_row = emails.setdefault(athlete.email, athlete.row)
            person = (athlete.first_name.casefold(), athlete.last_name.casefold(), athlete.group)
            other = people.setdefault(person, athlete)
            if first_row != athlete.row:
                add(
                    "Email Address", "ERROR", f"Same email as row {first_row}",
                    "Confirm whether it's a duplicate athlete or a typo",
                    f"their email ({athlete.email}) is also on row {first_row}, is this a duplicate or a typo?",
                )  # fmt: skip
            elif other is not athlete and all(person):
                add(
                    "Email Address", "WARNING",
                    f"Same name and group as row {other.row} but a different email",
                    "Ask the coach which email is correct",
                    f"they're listed twice, is {other.email} or {athlete.email} correct?",
                )  # fmt: skip
        athletes.append(athlete)
        issues += found
    return athletes, issues

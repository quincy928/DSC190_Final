"""Normalize names, sex, dates of birth and emails.

Each normalize_* function takes raw text and returns (clean value, reasons).
Values that cannot be trusted come back blank, and the original text is kept
in the change log so nothing is lost.
"""

import re
from dataclasses import replace
from datetime import date, datetime

from onboard.models import FIELD_LABELS, Athlete, Change

Result = tuple[str, list[str]]

PLACEHOLDERS = {"n/a", "na", "none", "null", "nan", "tbd", "unknown", "?", "-", "--"}
SEX_VALUES = {
    "m": "Male", "male": "Male", "man": "Male", "men": "Male",
    "f": "Female", "female": "Female", "w": "Female", "woman": "Female", "women": "Female",
}  # fmt: skip
# Slashes, dots and dashes are unified before parsing. US rosters are month-first.
DATE_FORMATS = ("%Y/%m/%d", "%m/%d/%Y", "%m/%d/%y", "%B %d %Y", "%b %d %Y")
MIN_AGE, MAX_AGE = 13, 80
EMAIL_PATTERN = re.compile(
    r"[a-z0-9_%+'-]+(\.[a-z0-9_%+'-]+)*@([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}"
)


def normalize_whitespace(value: str) -> Result:
    """Trim the ends and collapse runs of whitespace to one space."""
    cleaned = " ".join(value.replace("\u200b", "").replace("\ufeff", "").split())
    return cleaned, ["removed extra whitespace"] if cleaned != value else []


def _capitalize_word(word: str) -> str:
    if word.upper() in {"II", "III", "IV"}:
        return word.upper()
    # Capitalize each part of hyphenated and apostrophe names (O'Brien, Smith-Jones).
    word = re.sub(r"[^\W\d_]+", lambda m: m[0].capitalize(), word)
    return re.sub(r"\bMc([a-z])(?=[a-z])", lambda m: "Mc" + m[1].upper(), word)


def normalize_name(value: str) -> Result:
    """Fix ALL CAPS and all lowercase names; mixed case is assumed deliberate."""
    if len(value) == 2 and value.isupper():
        return value, []  # probably initials, like TJ
    if value.isupper() or value.islower():
        fixed = " ".join(_capitalize_word(word) for word in value.split(" "))
        if fixed != value:
            return fixed, ["fixed capitalization"]
    return value, []


def normalize_sex(value: str) -> Result:
    if not value:
        return "", []
    sex = SEX_VALUES.get(value.lower().rstrip("."), "")
    if not sex:
        return "", ["unrecognized sex, left blank"]
    return sex, ["standardized sex"] if sex != value else []


def normalize_dob(value: str, today: date | None = None) -> Result:
    """Convert a date to YYYY-MM-DD, reading numeric dates as month/day/year."""
    if not value:
        return "", []
    today = today or date.today()
    text = re.sub(r"[ T]\d{1,2}:\d{2}(:\d{2})?$", "", value)  # Excel adds 00:00:00
    text = re.sub(r"[-./]", "/", text) if text[0].isdigit() else re.sub(r"[.,\s]+", " ", text)
    for fmt in DATE_FORMATS:
        try:
            dob = datetime.strptime(text, fmt).date()
        except ValueError:
            continue
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
        if not MIN_AGE <= age <= MAX_AGE:
            return "", ["date of birth gives an unlikely age, left blank"]
        iso = dob.isoformat()
        if iso == value:
            return iso, []
        numeric = fmt.startswith("%m")
        return iso, ["standardized date" + (" (read as month/day/year)" if numeric else "")]
    return "", ["unreadable date, left blank"]


def normalize_email(value: str) -> Result:
    """Lowercase, unwrap (a@b.edu) or <a@b.edu>, and blank out invalid addresses."""
    if not value:
        return "", []
    email = value.strip("()<> ").lower()
    if not EMAIL_PATTERN.fullmatch(email):
        return "", ["invalid email, left blank"]
    return email, ["standardized email"] if email != value else []


NORMALIZERS = {
    "first_name": normalize_name,
    "last_name": normalize_name,
    "sex": normalize_sex,
    "dob": normalize_dob,
    "email": normalize_email,
}


def normalize_athlete(raw: Athlete) -> tuple[Athlete, list[Change]]:
    """Clean every field except sport matching, logging one Change per edited field."""
    cleaned: dict[str, str] = {}
    reasons: dict[str, list[str]] = {}
    for field in FIELD_LABELS:
        value, why = normalize_whitespace(getattr(raw, field))
        if not field.endswith("_name") and value.lower() in PLACEHOLDERS:
            value, why = "", ["placeholder text, left blank"]
        if field in NORMALIZERS:
            value, more = NORMALIZERS[field](value)
            why = why + more
        cleaned[field], reasons[field] = value, why

    athlete = replace(raw, **cleaned)
    changes = [
        Change(raw.row, athlete.label, field, getattr(raw, field), cleaned[field], ", ".join(why))
        for field, why in reasons.items()
        if why
    ]
    return athlete, changes

"""Check and normalize names, email, sex, date of birth and phone number.

Each check takes whitespace-trimmed text and returns (clean value, issues),
following docs/VALIDATION_RULES.md.
"""

import re
import unicodedata
from datetime import date, datetime

from onboard.models import Issue

Result = tuple[str, list[Issue]]

PLACEHOLDERS = {"n/a", "na", "none", "null", "nan", "tbd", "unknown", "?", "-", "--"}
PARTICLES = {"da", "de", "del", "della", "der", "di", "dos", "du", "la", "van", "von"}
SEX_VALUES = {
    "m": "Male", "male": "Male", "man": "Male", "men": "Male", "mens": "Male",
    "f": "Female", "w": "Female", "female": "Female", "woman": "Female", "women": "Female",
    "womens": "Female",
}  # fmt: skip
EMAIL_PATTERN = re.compile(
    r"[a-z0-9_%+'-]+(\.[a-z0-9_%+'-]+)*@([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,}"
)
# Listed by hand because look-alikes such as ymail.com and ucsb.edu are real domains.
DOMAIN_TYPOS = {
    "gmial.com": "gmail.com", "gmai.com": "gmail.com", "gmal.com": "gmail.com",
    "gamil.com": "gmail.com", "gnail.com": "gmail.com", "gmaill.com": "gmail.com",
    "gmail.co": "gmail.com", "gmail.cm": "gmail.com", "gmail.om": "gmail.com",
    "yaho.com": "yahoo.com", "yahooo.com": "yahoo.com", "yhaoo.com": "yahoo.com",
    "hotmial.com": "hotmail.com", "hotmai.com": "hotmail.com",
    "outlok.com": "outlook.com", "outloook.com": "outlook.com",
    "iclod.com": "icloud.com", "icoud.com": "icloud.com",
    "uscd.edu": "ucsd.edu", "ucds.edu": "ucsd.edu", "usdc.edu": "ucsd.edu",
}  # fmt: skip
ENDING_TYPOS = {
    "edi": "edu", "edy": "edu", "eud": "edu", "ed": "edu", "con": "com", "cmo": "com",
    "ocm": "com", "comm": "com", "vom": "com",
}  # fmt: skip
# Numeric dates are tried month-first, so day-first only applies when the first
# number can't be a month.
DATE_FORMATS = (
    "%Y/%m/%d", "%m/%d/%Y", "%m/%d/%y", "%d/%m/%Y", "%d/%m/%y",
    "%B %d %Y", "%b %d %Y", "%d %B %Y", "%d %b %Y", "%d %b %y",
)  # fmt: skip
MIN_AGE, MAX_AGE = 16, 30


def trim(value: str) -> str:
    """Trim the ends and collapse runs of whitespace to one space."""
    return " ".join(value.replace("\u200b", "").replace("\ufeff", "").split())


def _title_case(name: str, is_last_name: bool) -> str:
    words = name.split(" ")
    for i, word in enumerate(words):
        if word.upper() in {"II", "III", "IV"}:
            words[i] = word.upper()
        elif is_last_name and i < len(words) - 1 and word.lower() in PARTICLES:
            words[i] = word.lower()
        else:
            # Capitalize each part of hyphenated and apostrophe names.
            word = re.sub(r"[^\W\d_]+", lambda m: m[0].capitalize(), word)
            words[i] = re.sub(r"\bMc([a-z])(?=[a-z])", lambda m: "Mc" + m[1].upper(), word)
    return " ".join(words)


def check_name(value: str, field: str) -> Result:
    """Fix ALL CAPS and all lowercase names; mixed case is assumed deliberate."""
    label = field.lower()
    if not value:
        fix = "Ask the coach for the athlete's full name"
        return "", [Issue(field, "ERROR", f"{field} is blank", fix, f"I need their {label}")]
    is_last_name = field == "Last name"
    name = unicodedata.normalize("NFC", value)
    initials = not is_last_name and len(name) == 2 and name.isupper()  # TJ, not Tj
    if (name.isupper() or name.islower()) and not initials:
        name = _title_case(name, is_last_name)
    if all(char.isalpha() or char in " '‘’-." for char in name):
        return name, []
    issue = Issue(
        field, "WARNING", f'"{name}" contains digits or symbols',
        "Confirm spelling with the coach", f'is "{name}" spelled right?',
    )  # fmt: skip
    return name, [issue]


def _suggest_domain(domain: str) -> str:
    """Return the likely intended domain, or the same one if it looks fine."""
    host, _, ending = domain.rpartition(".")
    domain = f"{host}.{ENDING_TYPOS.get(ending, ending)}"
    return DOMAIN_TYPOS.get(domain, domain)


def check_email(value: str) -> Result:
    """Lowercase, unwrap "(a@b.edu)", and flag blank, invalid or mistyped addresses."""
    field = "Email Address"
    if not value:
        fix = "Ask the coach for the athlete's email"
        return "", [Issue(field, "ERROR", "Email is blank", fix, "I need their email")]
    email = value.strip("()<> ").lower()
    if not EMAIL_PATTERN.fullmatch(email):
        issue = Issue(
            field, "ERROR", f'"{value}" is not a valid email',
            "Ask the coach to confirm the address",
            f'"{value}" isn\'t a working email, what should it be?',
        )  # fmt: skip
        return email, [issue]
    user, _, domain = email.partition("@")
    suggested = _suggest_domain(domain)
    if suggested == domain:
        return email, []
    issue = Issue(
        field, "WARNING", f'"{domain}" looks like a typo',
        f"Confirm with the coach: did they mean {user}@{suggested}?",
        f"is their email {email}, or did you mean {user}@{suggested}?",
    )  # fmt: skip
    return email, [issue]


def check_sex(value: str) -> Result:
    if not value:
        fix = "Ask the coach for the athlete's sex"
        return "", [Issue("Sex", "ERROR", "Sex is blank", fix, "I need their sex (Male or Female)")]
    sex = SEX_VALUES.get(value.lower().rstrip(".").replace("'", ""), "")
    if sex:
        return sex, []
    issue = Issue(
        "Sex", "ERROR", f'"{value}" is not a recognized value',
        "Ask the coach for the athlete's sex",
        f'I couldn\'t read "{value}" for sex, should it be Male or Female?',
    )  # fmt: skip
    return value, [issue]


def _parse_date(value: str) -> tuple[date, str] | None:
    """Return the date and the format that matched it."""
    text = re.sub(r"[ T]\d{1,2}:\d{2}(:\d{2})?$", "", value)  # Excel adds 00:00:00
    # Dates with a month name are split on spaces, numeric ones on slashes.
    has_month_name = any(char.isalpha() for char in text)
    text = re.sub(r"[-./,\s]+", " " if has_month_name else "/", text).strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date(), fmt
        except ValueError:
            continue
    return None


def check_dob(value: str, today: date) -> Result:
    """Convert a date to YYYY-MM-DD and flag blank, unreadable or unlikely ones."""
    field = "Date of Birth"
    if not value:
        fix = "Ask the coach for the DOB"
        return "", [Issue(field, "WARNING", "Date of birth is blank", fix, "I need their date of birth")]
    parsed = _parse_date(value)
    if not parsed:
        issue = Issue(
            field, "WARNING", f'Could not read "{value}" as a date, left blank',
            "Ask the coach for the DOB",
            f'I couldn\'t read "{value}" as a date of birth, what should it be?',
        )  # fmt: skip
        return "", [issue]

    dob, fmt = parsed
    issues = []
    if fmt.startswith("%m") and dob.day <= 12 and dob.day != dob.month:
        message = f'Changed "{value}" to "{dob.isoformat()}" (ambiguous, read as month first)'
        issues.append(Issue(field, "FIX", message))
    age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
    if not MIN_AGE <= age <= MAX_AGE:
        issue = Issue(
            field, "WARNING", f"{dob.isoformat()} is outside the expected age of 16 to 30",
            "Confirm with the coach (likely a typo)",
            f"is {dob.isoformat()} the right date of birth?",
        )  # fmt: skip
        issues.append(issue)
    return dob.isoformat(), issues


def check_phone(value: str) -> Result:
    """Format US numbers as (XXX) XXX-XXXX and leave anything else alone."""
    digits = re.sub(r"[^\w]|_", "", value)
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if not value:
        return "", []
    if re.fullmatch(r"[0-9]{10}", digits):
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}", []
    issue = Issue(
        "Phone number", "WARNING", f'"{value}" is not a 10-digit US number, left as is',
        "Ask the coach to confirm the phone number", f'is "{value}" the right phone number?',
    )  # fmt: skip
    return value, [issue]

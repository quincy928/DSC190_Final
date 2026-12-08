"""Generate usernames, temporary passwords and Teamworks AMS import rows."""

import re
import secrets
import string
import unicodedata

from onboard.models import Athlete

AMS_COLUMNS = [
    "first_name", "last_name", "username", "email", "dob", "password", "active", "sex", "sport",
]  # fmt: skip
PASSWORD_LENGTH = 12
# Letters and digits that are easy to misread (0/O, 1/l/I) are left out.
PASSWORD_ALPHABET = "".join(c for c in string.ascii_letters + string.digits if c not in "0O1lI")
# Letters that Unicode decomposition does not reduce to ASCII.
ASCII_LETTERS = str.maketrans(
    {"ø": "o", "ł": "l", "đ": "d", "ð": "d", "þ": "th", "æ": "ae", "œ": "oe", "ı": "i"}
)


def _ascii_slug(name: str) -> str:
    text = unicodedata.normalize("NFKD", name.casefold().translate(ASCII_LETTERS))
    return re.sub(r"[^a-z0-9]", "", text)


def make_usernames(athletes: list[Athlete]) -> list[str]:
    """Return firstname.lastname for each athlete, numbering repeats (maya.chen2).

    The username is blank when either half of the name is missing.
    """
    usernames: list[str] = []
    taken: set[str] = set()
    for athlete in athletes:
        first, last = _ascii_slug(athlete.first_name), _ascii_slug(athlete.last_name)
        if not first or not last:
            usernames.append("")
            continue
        base = username = f"{first}.{last}"
        suffix = 2
        while username in taken:
            username = f"{base}{suffix}"
            suffix += 1
        taken.add(username)
        usernames.append(username)
    return usernames


def make_password() -> str:
    """Return a random temporary password with upper case, lower case and a digit."""
    while True:
        password = "".join(secrets.choice(PASSWORD_ALPHABET) for _ in range(PASSWORD_LENGTH))
        if (
            any(c.isupper() for c in password)
            and any(c.islower() for c in password)
            and any(c.isdigit() for c in password)
        ):
            return password


def ams_rows(athletes: list[Athlete]) -> list[dict[str, object]]:
    """Build one AMS import row per athlete, with the keys in AMS_COLUMNS."""
    return [
        {
            "first_name": athlete.first_name,
            "last_name": athlete.last_name,
            "username": username,
            "email": athlete.email,
            "dob": athlete.dob,
            "password": make_password(),
            "active": True,
            "sex": athlete.sex,
            "sport": athlete.sport,
        }
        for athlete, username in zip(athletes, make_usernames(athletes), strict=True)
    ]

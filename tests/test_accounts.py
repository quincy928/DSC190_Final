"""Tests for username and password generation."""

from onboard.accounts import make_password, make_usernames
from onboard.models import Athlete


def test_usernames_are_ascii_and_unique() -> None:
    names = [("José", "Ramírez"), ("Maya", "Chen"), ("Maya", "Chen"), ("Hannah", "O'Brien"), ("", "Li")]
    athletes = [Athlete(row, first, last) for row, (first, last) in enumerate(names, start=2)]
    assert make_usernames(athletes) == [
        "jose.ramirez", "maya.chen", "maya.chen2", "hannah.obrien", "",
    ]  # fmt: skip


def test_passwords_are_random_and_mixed() -> None:
    passwords = {make_password() for _ in range(50)}
    assert len(passwords) == 50
    for password in passwords:
        assert len(password) == 12
        assert any(c.isupper() for c in password)
        assert any(c.islower() for c in password)
        assert any(c.isdigit() for c in password)

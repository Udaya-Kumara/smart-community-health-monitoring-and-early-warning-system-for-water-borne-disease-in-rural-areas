"""Small reusable input-validation helpers used across forms."""
import re

USERNAME_RE = re.compile(r"^[a-zA-Z0-9_]{3,50}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_RE = re.compile(r"^[6-9]\d{9}$")


def is_valid_username(value: str) -> bool:
    return bool(value) and bool(USERNAME_RE.match(value))


def is_valid_email(value: str) -> bool:
    return bool(value) and bool(EMAIL_RE.match(value))


def is_valid_phone(value: str) -> bool:
    return bool(value) and bool(PHONE_RE.match(value))


def is_strong_password(value: str) -> bool:
    """At least 8 chars, one letter, one digit."""
    if not value or len(value) < 8:
        return False
    return bool(re.search(r"[A-Za-z]", value)) and bool(re.search(r"\d", value))

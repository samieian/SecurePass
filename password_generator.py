"""Cryptographically secure password generation with no persistence."""
from __future__ import annotations
import secrets
import string

MIN_LENGTH = 10
MAX_LENGTH = 15
CHARACTER_GROUPS = {
    "lowercase": string.ascii_lowercase,
    "uppercase": string.ascii_uppercase,
    "digits": string.digits,
    "symbols": "!@#$%^&*()-_=+[]{}?",
}

def generate_password(length: int = 15, *, lowercase: bool = True,
                      uppercase: bool = True, digits: bool = True,
                      symbols: bool = True) -> str:
    """Generate an OS-CSPRNG password including each selected character class."""
    if isinstance(length, bool) or not isinstance(length, int):
        raise TypeError("length must be an integer")
    if not MIN_LENGTH <= length <= MAX_LENGTH:
        raise ValueError(f"length must be between {MIN_LENGTH} and {MAX_LENGTH}")
    choices = (lowercase, uppercase, digits, symbols)
    if any(type(value) is not bool for value in choices):
        raise TypeError("character options must be booleans")
    enabled = [chars for active, chars in zip(choices, CHARACTER_GROUPS.values()) if active]
    if not enabled:
        raise ValueError("select at least one character type")
    alphabet = "".join(enabled)
    password = [secrets.choice(chars) for chars in enabled]
    password.extend(secrets.choice(alphabet) for _ in range(length - len(password)))
    secrets.SystemRandom().shuffle(password)
    return "".join(password)

"""Input validation (presentation layer helper).

Accepted amounts: 10000, 10,000, $10,000, 250.50 (at most 2 decimals).
Rejected: blank, letters, negative, zero, scientific notation (1e5),
more than 2 decimals, below MIN_AMOUNT or above MAX_AMOUNT.
"""
import re
from typing import List, Optional, Tuple

from models import PROFILES

MIN_AMOUNT = 1.0
MAX_AMOUNT = 1_000_000_000.0

_PLAIN = re.compile(r"^[0-9]+(\.[0-9]{1,2})?$")
_THOUSANDS = re.compile(r"^[0-9]{1,3}(,[0-9]{3})+(\.[0-9]{1,2})?$")


class InputError(ValueError):
    """Raised for invalid input. `errors` holds one clear message per problem."""

    def __init__(self, errors: List[str]):
        self.errors = list(errors)
        super().__init__(" ".join(self.errors))


def parse_amount(amount_text: Optional[str]) -> float:
    """Return the amount as a float or raise InputError."""
    if amount_text is None or not str(amount_text).strip():
        raise InputError(["Please enter an investment amount."])

    text = str(amount_text).strip()
    if text.startswith("$"):
        text = text[1:].strip()
    if text.startswith("-"):
        raise InputError(["The investment amount cannot be negative."])
    if not (_PLAIN.match(text) or _THOUSANDS.match(text)):
        if re.match(r"^[0-9]+\.[0-9]{3,}$", text):
            raise InputError(["Use at most 2 decimal places (cents)."])
        raise InputError(["The investment amount must be a number, for example 10000 or 10,000.50."])

    value = float(text.replace(",", ""))
    if value == 0:
        raise InputError(["The investment amount must be greater than zero."])
    if value < MIN_AMOUNT:
        raise InputError(["The minimum investment amount is $%.2f." % MIN_AMOUNT])
    if value > MAX_AMOUNT:
        raise InputError(["The maximum investment amount is $%s." % format(int(MAX_AMOUNT), ",")])
    return value


def parse_profile(profile_text: Optional[str]) -> str:
    """Return the canonical profile name or raise InputError."""
    if profile_text is None or not str(profile_text).strip():
        raise InputError(["Please choose a risk profile."])
    wanted = str(profile_text).strip().lower()
    for name in PROFILES:
        if name.lower() == wanted:
            return name
    raise InputError(["Unknown risk profile. Choose one of: %s." % ", ".join(PROFILES)])


def validate_input(amount_text: Optional[str], profile_text: Optional[str]) -> Tuple[float, str]:
    """Validate both inputs. Returns (amount, profile) or raises InputError
    containing every problem found."""
    errors: List[str] = []
    amount = 0.0
    profile = ""
    try:
        amount = parse_amount(amount_text)
    except InputError as exc:
        errors.extend(exc.errors)
    try:
        profile = parse_profile(profile_text)
    except InputError as exc:
        errors.extend(exc.errors)
    if errors:
        raise InputError(errors)
    return amount, profile
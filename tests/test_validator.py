"""AC4: blank, negative, zero and non-numeric input is rejected with a clear message.

Equivalence classes: valid formats, blank, non-numeric, negative, zero, too many
decimals, below the minimum, above the maximum. Boundary values: 0, 0.99, 1, 1e9, 1e9+0.01.
"""
import pytest

from validator import InputError, parse_amount, parse_profile, validate_input


@pytest.mark.parametrize("text, expected", [
    ("10000", 10000.0),
    ("10,000", 10000.0),
    ("$10,000", 10000.0),
    ("$ 500", 500.0),
    ("  250.50  ", 250.5),
    ("100.5", 100.5),
    ("1", 1.0),                                  # lower boundary
    ("1,000,000,000", 1_000_000_000.0),          # upper boundary
])
def test_valid_amounts(text, expected):
    assert parse_amount(text) == expected


@pytest.mark.parametrize("text, message_part", [
    ("", "enter"),
    ("   ", "enter"),
    (None, "enter"),
    ("abc", "must be a number"),
    ("10k", "must be a number"),
    ("1e5", "must be a number"),                 # scientific notation
    ("NaN", "must be a number"),
    ("inf", "must be a number"),
    ("$", "must be a number"),
    ("5 000", "must be a number"),
    ("1,00", "must be a number"),                # wrong thousands separator
    ("\u0661\u0662\u0663", "must be a number"),  # non-ASCII digits
    ("-500", "negative"),
    ("--5", "negative"),
    ("0", "greater than zero"),
    ("0.00", "greater than zero"),
    ("0.99", "minimum"),                         # just below the lower boundary
    ("10.123", "2 decimal"),
    ("1,000,000,000.01", "maximum"),             # just above the upper boundary
    ("1,000,000,001", "maximum"),
])
def test_invalid_amounts_are_rejected_with_a_clear_message(text, message_part):
    with pytest.raises(InputError) as exc:
        parse_amount(text)
    assert len(exc.value.errors) == 1
    assert message_part in exc.value.errors[0]


@pytest.mark.parametrize("text, expected", [
    ("Conservative", "Conservative"),
    ("balanced", "Balanced"),
    ("  GROWTH ", "Growth"),
])
def test_valid_profiles_are_case_insensitive(text, expected):
    assert parse_profile(text) == expected


@pytest.mark.parametrize("text", ["", "   ", None, "Aggressive", "x"])
def test_invalid_profiles_are_rejected(text):
    with pytest.raises(InputError):
        parse_profile(text)


def test_validate_input_returns_amount_and_profile():
    assert validate_input("$10,000", "growth") == (10000.0, "Growth")


def test_validate_input_reports_every_problem_at_once():
    with pytest.raises(InputError) as exc:
        validate_input("abc", None)
    assert len(exc.value.errors) == 2


def test_input_error_is_a_value_error():
    assert issubclass(InputError, ValueError)
"""Money helpers.

The blueprint requires storing all monetary amounts as integer minor units
(paise for INR) — never floating point. These helpers convert, validate and
format money values consistently across the platform.
"""
from __future__ import annotations

from decimal import Decimal


# ISO 4217 sub-unit precision per currency. 2 for most, 0 for JPY etc.
CURRENCY_DECIMALS = {
    "INR": 2,
    "USD": 2,
    "EUR": 2,
    "GBP": 2,
    "AED": 2,
    "SGD": 2,
    "JPY": 0,
    "KRW": 0,
}


class MoneyError(ValueError):
    pass


def currency_decimals(currency: str) -> int:
    return CURRENCY_DECIMALS.get(currency.upper(), 2)


def to_minor_units(amount: int | float | str | Decimal, currency: str = "INR") -> int:
    """Convert a major-unit amount (e.g. rupees) into integer minor units."""
    decimals = currency_decimals(currency)
    value = Decimal(str(amount))
    if value < 0:
        raise MoneyError("Amount must be non-negative")
    scaled = (value * (Decimal(10) ** decimals)).quantize(Decimal(1))
    return int(scaled)


def to_major_units(amount_minor: int, currency: str = "INR") -> Decimal:
    """Convert integer minor units back to a Decimal major-unit value."""
    decimals = currency_decimals(currency)
    return Decimal(amount_minor) / (Decimal(10) ** decimals)


def format_money(amount_minor: int, currency: str = "INR") -> str:
    """Human-readable representation, e.g. ₹1,499.00."""
    major = to_major_units(amount_minor, currency)
    symbol = _CURRENCY_SYMBOL.get(currency.upper(), currency.upper() + " ")
    decimals = currency_decimals(currency)
    return f"{symbol}{major:,.{decimals}f}"


_CURRENCY_SYMBOL = {
    "INR": "₹",
    "USD": "$",
    "EUR": "€",
    "GBP": "£",
    "AED": "AED ",
    "SGD": "S$",
    "JPY": "¥",
    "KRW": "₩",
}


def assert_same_currency(a: str, b: str) -> None:
    if a.upper() != b.upper():
        raise MoneyError(f"Currency mismatch: {a} vs {b}")

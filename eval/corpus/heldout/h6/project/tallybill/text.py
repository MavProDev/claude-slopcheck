"""Small helpers for names, dates and money as people type and read them."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from .errors import BillError

CENT = Decimal("0.01")


def clean(value):
    """Collapse runs of white space and strip the ends."""
    return " ".join((value or "").split())


def fold(value):
    """The form in which two spellings of a name compare equal."""
    return clean(value).casefold()


def parse_day(value):
    try:
        return date.fromisoformat(clean(value))
    except ValueError:
        raise BillError(f"not a date: {value!r} (write it as 2026-03-31)") from None


def to_cents(amount):
    return Decimal(amount).quantize(CENT, rounding=ROUND_HALF_UP)


def format_money(amount, currency=""):
    shown = f"{to_cents(amount):,.2f}"
    return f"{shown} {currency}" if currency else shown


def format_hours(minutes):
    """Minutes as h:mm, the way they appear on an invoice."""
    return f"{minutes // 60}:{minutes % 60:02d}"

"""Reading and rounding of durations. Everything is whole minutes."""

import re
from decimal import ROUND_HALF_UP, Decimal

from .errors import BillError

CLOCK = re.compile(r"(\d+):([0-5]\d)", re.ASCII)
DECIMAL = re.compile(r"\d+(?:\.\d+)?|\.\d+", re.ASCII)
UNITS = re.compile(r"(?:(\d+)\s*h)?\s*(?:(\d+)\s*m)?", re.ASCII | re.IGNORECASE)


def parse_duration(value):
    """Minutes in '1:30', '1.5', '1h30m', '2h' or '45m'."""
    text = value.strip()
    if match := CLOCK.fullmatch(text):
        minutes = int(match[1]) * 60 + int(match[2])
    elif DECIMAL.fullmatch(text):
        exact = Decimal(text) * 60
        minutes = int(exact.quantize(Decimal(1), rounding=ROUND_HALF_UP))
    elif match := UNITS.fullmatch(text):
        minutes = int(match[1] or 0) * 60 + int(match[2] or 0)
    else:
        raise BillError(f"not a duration: {value!r}")
    if minutes == 0:
        raise BillError(f"duration must be at least a minute: {value!r}")
    return minutes


def round_up(minutes, increment):
    """The billed length of an entry of this many minutes."""
    return -(-minutes // increment) * increment

"""Turn text from the command line and from CSV files into values."""
import re
from datetime import date
from decimal import Decimal

from .errors import StockError

UNITS = ("pcs", "box", "kg", "m", "l")
WHOLE_UNITS = ("pcs", "box")

_CODE = re.compile(r"[A-Z0-9][A-Z0-9._-]{0,31}")
_QUANTITY = re.compile(r"[0-9]{1,9}(\.[0-9]{1,3})?")
_COST = re.compile(r"[0-9]{1,9}(\.[0-9]{1,4})?")


def parse_code(text, what="SKU"):
    """SKUs and locations: upper case, no spaces."""
    code = text.strip().upper()
    if not _CODE.fullmatch(code):
        raise StockError(f"not a valid {what}: {text!r}")
    return code


def parse_quantity(text, signed=False):
    text = text.strip()
    digits = text[1:] if signed and text[:1] in ("+", "-") else text
    if not _QUANTITY.fullmatch(digits):
        raise StockError(f"not a valid quantity: {text!r}")
    return Decimal(text)


def require_whole(quantity, item):
    """Refuse a fraction of something that is counted in whole units."""
    if item.unit in WHOLE_UNITS and quantity != quantity.to_integral_value():
        raise StockError(f"{item.sku} is counted in whole {item.unit}")
    return quantity


def parse_cost(text):
    text = text.strip()
    if not _COST.fullmatch(text):
        raise StockError(f"not a valid cost: {text!r}")
    return Decimal(text)


def parse_day(text, today=None):
    """Return the day as YYYY-MM-DD. Days after today are refused."""
    try:
        day = date.fromisoformat(text.strip())
    except ValueError:
        raise StockError(f"not a valid date: {text!r}") from None
    if day > (today or date.today()):
        raise StockError(f"{day.isoformat()} is in the future")
    return day.isoformat()


def clean_text(text):
    """Names and notes are kept on one line."""
    return " ".join(text.split())


def format_quantity(quantity):
    return f"{quantity.normalize():f}" if quantity else "0"

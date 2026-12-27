"""Record a delivery from a CSV file."""
from .csvfiles import at_line, read_rows
from .errors import StockError
from .ledger import DEFAULT_LOCATION
from .parsing import parse_code, parse_cost, parse_day, parse_quantity, require_whole

REQUIRED = ("sku", "quantity", "cost")
OPTIONAL = ("location", "date", "note")


def import_receipts(book, path, day):
    """Receive every line of the file; `day` is for lines without a date."""
    receipts = []
    for line, row in read_rows(path, REQUIRED, OPTIONAL):
        try:
            receipts.append(_read_receipt(book, row, day))
        except StockError as error:
            raise at_line(path, line, error) from None
    return [book.receive(**receipt) for receipt in receipts]


def _read_receipt(book, row, day):
    item = book.item(row["sku"])
    quantity = require_whole(parse_quantity(row["quantity"]), item)
    if quantity == 0:
        raise StockError("the quantity must be more than zero")
    return {
        "sku": item.sku,
        "quantity": quantity,
        "cost": parse_cost(row["cost"]),
        "day": parse_day(row["date"]) if row["date"] else day,
        "location": parse_code(row["location"] or DEFAULT_LOCATION, "location"),
        "note": row["note"],
    }

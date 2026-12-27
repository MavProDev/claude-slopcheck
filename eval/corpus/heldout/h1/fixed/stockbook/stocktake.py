"""Counting the shelves: a sheet to fill in, and the corrections that follow."""
from .csvfiles import at_line, read_rows, write_rows
from .errors import StockError
from .parsing import parse_code, parse_quantity, require_whole

HEADER = ("sku", "name", "unit", "location", "counted")


def write_sheet(book, location, stream):
    """A line for every item, with the last column left open."""
    location = parse_code(location, "location")
    rows = ((item.sku, item.name, item.unit, location, "") for item in book.sorted_items())
    write_rows(stream, HEADER, rows)


def read_sheet(book, path):
    """Return {(sku, location): counted}. Lines without a count are left out."""
    counts = {}
    for line, row in read_rows(path, ("sku", "location", "counted")):
        if not row["counted"]:
            continue
        try:
            item = book.item(row["sku"])
            place = (item.sku, parse_code(row["location"], "location"))
            if place in counts:
                raise StockError(f"{item.sku} at {place[1]} was counted twice")
            counts[place] = require_whole(parse_quantity(row["counted"]), item)
        except StockError as error:
            raise at_line(path, line, error) from None
    return counts


def apply_counts(book, counts, day):
    """Adjust the book to a count made at the end of `day`."""
    adjustments = []
    for (sku, location), counted in sorted(counts.items()):
        difference = counted - book.balance(sku, location, day)
        if difference:
            adjustments.append(book.adjust(sku, difference, day, location, note="stock count"))
    return adjustments

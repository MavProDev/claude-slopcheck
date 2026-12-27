"""Tables for the terminal."""
from .models import TRANSFER
from .parsing import format_quantity
from .valuation import stock_value


def table(header, rows, right=()):
    """Align columns; those named in `right` are set to the right."""
    lines = [header, *rows]
    widths = [max(len(line[i]) for line in lines) for i in range(len(header))]
    out = []
    for line in lines:
        cells = [
            cell.rjust(width) if name in right else cell.ljust(width)
            for name, cell, width in zip(header, line, widths)
        ]
        out.append("  ".join(cells).rstrip())
    return "\n".join(out)


def items_report(book):
    if not book.items:
        return "No items."
    rows = [
        (item.sku, item.name, item.unit,
         "-" if item.reorder is None else format_quantity(item.reorder))
        for item in book.sorted_items()
    ]
    return table(("SKU", "NAME", "UNIT", "REORDER"), rows, right=("REORDER",))


def stock_report(book, location=None, until=None):
    rows = []
    for item in book.sorted_items():
        for place in [location] if location else book.locations():
            quantity = book.balance(item.sku, place, until)
            if quantity:
                rows.append((item.sku, item.name, place, format_quantity(quantity), item.unit))
    if not rows:
        return "No stock."
    return table(("SKU", "NAME", "LOCATION", "QUANTITY", "UNIT"), rows, right=("QUANTITY",))


def low_items(book):
    """Items to order again, as (item, stock in all locations)."""
    found = []
    for item in book.sorted_items():
        if item.reorder is None:
            continue
        total = book.balance(item.sku)
        if total <= item.reorder:
            found.append((item, total))
    return found


def low_report(book):
    rows = [
        (item.sku, item.name, format_quantity(total), format_quantity(item.reorder), item.unit)
        for item, total in low_items(book)
    ]
    if not rows:
        return "Nothing to order."
    return table(("SKU", "NAME", "STOCK", "REORDER", "UNIT"), rows, right=("STOCK", "REORDER"))


def history(book, sku=None, since=None, limit=None):
    movements = [m for m in book.in_order(sku) if since is None or m.day >= since]
    return movements if limit is None else movements[-limit:]


def history_report(book, sku=None, since=None, limit=None):
    rows = []
    for m in history(book, sku, since, limit):
        if m.kind == TRANSFER:
            place, quantity = f"{m.location} > {m.to_location}", m.quantity
        else:
            place, quantity = m.location, m.change()
        rows.append((str(m.number), m.day, m.kind, m.sku, format_quantity(quantity), place, m.note))
    if not rows:
        return "No movements."
    header = ("NO", "DATE", "KIND", "SKU", "QUANTITY", "LOCATION", "NOTE")
    return table(header, rows, right=("NO", "QUANTITY"))


def value_report(book, until=None):
    rows, total = stock_value(book, until)
    lines = [
        (item.sku, item.name, format_quantity(quantity), item.unit, str(value))
        for item, quantity, value in rows
    ]
    lines.append(("TOTAL", "", "", "", str(total)))
    return table(("SKU", "NAME", "QUANTITY", "UNIT", "VALUE"), lines, right=("QUANTITY", "VALUE"))

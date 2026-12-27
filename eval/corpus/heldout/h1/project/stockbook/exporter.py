"""Write the movements as CSV, for a spreadsheet."""
from .csvfiles import write_rows
from .parsing import format_quantity

HEADER = ("number", "date", "kind", "sku", "name", "quantity", "unit",
          "location", "to_location", "cost", "note")


def export_movements(book, stream):
    write_rows(stream, HEADER, (_row(book, movement) for movement in book.in_order()))


def _row(book, movement):
    item = book.items[movement.sku]
    return (
        movement.number,
        movement.day,
        movement.kind,
        movement.sku,
        item.name,
        format_quantity(movement.quantity),
        item.unit,
        movement.location,
        movement.to_location or "",
        "" if movement.cost is None else movement.cost,
        movement.note,
    )

"""The command line."""
import argparse
import os
import sys
from datetime import date

from . import __version__, reports, storage
from .errors import StockError
from .exporter import export_movements
from .importer import import_receipts
from .ledger import DEFAULT_LOCATION
from .parsing import (
    UNITS, clean_text, format_quantity, parse_code, parse_cost, parse_day, parse_quantity,
    require_whole,
)
from .stocktake import apply_counts, read_sheet, write_sheet

DEFAULT_FILE = "stock.json"


def main(argv=None):
    args = build_parser().parse_args(argv)
    path = args.file or os.environ.get("STOCKBOOK_FILE") or DEFAULT_FILE
    try:
        book = storage.load(path)
        message = args.run(book, args)
        if args.changes:
            storage.save(book, path)
        if message:
            print(message)
    except (StockError, OSError) as error:
        print(f"stockbook: {error}", file=sys.stderr)
        return 1
    return 0


# Commands that change the book


def cmd_add(book, args):
    item = book.add_item(args.sku, args.name, args.unit)
    if args.reorder is not None:
        item.reorder = _quantity(item, args.reorder)
    return f"Added {item.sku}."


def cmd_edit(book, args):
    item = book.item(args.sku)
    if args.name is None and args.reorder is None:
        raise StockError("nothing to change, give --name or --reorder")
    if args.name is not None:
        name = clean_text(args.name)
        if not name:
            raise StockError("an item needs a name")
        item.name = name
    if args.reorder is not None:
        item.reorder = None if args.reorder == "none" else _quantity(item, args.reorder)
    return f"Changed {item.sku}."


def cmd_receive(book, args):
    quantity = _quantity(book.item(args.sku), args.quantity)
    movement = book.receive(
        args.sku, quantity, parse_cost(args.cost), _day(args), args.location, args.note)
    return _recorded(book, movement)


def cmd_issue(book, args):
    quantity = _quantity(book.item(args.sku), args.quantity)
    movement = book.issue(args.sku, quantity, _day(args), args.location, args.note)
    return _recorded(book, movement)


def cmd_adjust(book, args):
    quantity = _quantity(book.item(args.sku), args.quantity, signed=True)
    movement = book.adjust(args.sku, quantity, _day(args), args.location, args.note)
    return _recorded(book, movement)


def cmd_transfer(book, args):
    quantity = _quantity(book.item(args.sku), args.quantity)
    movement = book.transfer(
        args.sku, quantity, _day(args), args.source, args.target, args.note)
    return _recorded(book, movement)


def cmd_undo(book, args):
    movement = book.undo()
    return f"Took back #{movement.number}: {movement.kind} {movement.sku}."


def cmd_import(book, args):
    movements = import_receipts(book, args.csv, _day(args))
    return f"Received {len(movements)} lines."


def cmd_count_apply(book, args):
    counts = read_sheet(book, args.csv)
    adjustments = apply_counts(book, counts, _day(args))
    lines = [f"Counted {len(counts)}, corrected {len(adjustments)}."]
    for m in adjustments:
        lines.append(f"  {m.sku} at {m.location}: {'+' if m.quantity > 0 else ''}"
                     f"{format_quantity(m.quantity)}")
    return "\n".join(lines)


# Commands that only read


def cmd_items(book, args):
    return reports.items_report(book)


def cmd_stock(book, args):
    location = parse_code(args.location, "location") if args.location else None
    return reports.stock_report(book, location, _until(args))


def cmd_low(book, args):
    return reports.low_report(book)


def cmd_history(book, args):
    sku = book.item(args.sku).sku if args.sku else None
    since = parse_day(args.since) if args.since else None
    return reports.history_report(book, sku, since, args.limit)


def cmd_value(book, args):
    return reports.value_report(book, _until(args))


def cmd_export(book, args):
    export_movements(book, sys.stdout)


def cmd_count_sheet(book, args):
    write_sheet(book, args.location, sys.stdout)


# Helpers


def _quantity(item, text, signed=False):
    return require_whole(parse_quantity(text, signed), item)


def _day(args):
    return parse_day(args.date) if args.date else date.today().isoformat()


def _until(args):
    return parse_day(args.as_of) if args.as_of else None


def _recorded(book, movement):
    item = book.items[movement.sku]
    total = format_quantity(book.balance(item.sku))
    return f"Recorded #{movement.number}. {item.sku} in stock: {total} {item.unit}."


def _positive(text):
    number = int(text)
    if number < 1:
        raise ValueError(text)
    return number


_positive.__name__ = "count"


def build_parser():
    parser = argparse.ArgumentParser(prog="stockbook", description="Stock ledger for a small warehouse.")
    parser.add_argument("--version", action="version", version=f"stockbook {__version__}")
    parser.add_argument("--file", help="the book (default: $STOCKBOOK_FILE, or stock.json)")
    commands = parser.add_subparsers(title="commands", metavar="COMMAND", required=True)

    def command(name, run, text, changes=False, to=commands):
        sub = to.add_parser(name, help=text, description=text)
        sub.set_defaults(run=run, changes=changes)
        return sub

    def movement_options(sub, location=True):
        if location:
            sub.add_argument("--location", default=DEFAULT_LOCATION, help="default: %(default)s")
        sub.add_argument("--date", help="day of the movement, YYYY-MM-DD (default: today)")
        sub.add_argument("--note", default="", help="free text")

    sub = command("add", cmd_add, "add an item", changes=True)
    sub.add_argument("sku")
    sub.add_argument("name")
    sub.add_argument("--unit", choices=UNITS, default="pcs", help="default: %(default)s")
    sub.add_argument("--reorder", help="reorder level")

    sub = command("edit", cmd_edit, "change the name or reorder level of an item", changes=True)
    sub.add_argument("sku")
    sub.add_argument("--name")
    sub.add_argument("--reorder", help="new reorder level, or 'none'")

    sub = command("receive", cmd_receive, "record goods coming in", changes=True)
    sub.add_argument("sku")
    sub.add_argument("quantity")
    sub.add_argument("--cost", required=True, help="cost of one unit")
    movement_options(sub)

    sub = command("issue", cmd_issue, "record goods going out", changes=True)
    sub.add_argument("sku")
    sub.add_argument("quantity")
    movement_options(sub)

    sub = command("adjust", cmd_adjust, "correct the stock up or down", changes=True)
    sub.add_argument("sku")
    sub.add_argument("quantity", help="signed, such as -2 or 5")
    movement_options(sub)

    sub = command("transfer", cmd_transfer, "move goods between locations", changes=True)
    sub.add_argument("sku")
    sub.add_argument("quantity")
    sub.add_argument("source")
    sub.add_argument("target")
    movement_options(sub, location=False)

    command("undo", cmd_undo, "take back the movement entered last", changes=True)

    sub = command("import", cmd_import, "receive a delivery from a CSV file", changes=True)
    sub.add_argument("csv")
    sub.add_argument("--date", help="day for lines without a date (default: today)")

    count = commands.add_parser("count", help="count the stock")
    counting = count.add_subparsers(title="commands", metavar="COMMAND", required=True)
    sub = command("sheet", cmd_count_sheet, "print a sheet to fill in", to=counting)
    sub.add_argument("--location", default=DEFAULT_LOCATION, help="default: %(default)s")
    sub = command("apply", cmd_count_apply, "correct the book from a filled-in sheet",
                  changes=True, to=counting)
    sub.add_argument("csv")
    sub.add_argument("--date", help="day of the count (default: today)")

    command("items", cmd_items, "list the items")

    sub = command("stock", cmd_stock, "show the stock per location")
    sub.add_argument("--location")
    sub.add_argument("--as-of", metavar="DAY", help="stock at the end of this day")

    command("low", cmd_low, "list items to order again")

    sub = command("history", cmd_history, "list movements, oldest first")
    sub.add_argument("sku", nargs="?")
    sub.add_argument("--since", metavar="DAY", help="leave out earlier days")
    sub.add_argument("--limit", type=_positive, metavar="N", help="show only the N most recent")

    sub = command("value", cmd_value, "show what the stock is worth")
    sub.add_argument("--as-of", metavar="DAY", help="value at the end of this day")

    command("export", cmd_export, "print all movements as CSV")
    return parser

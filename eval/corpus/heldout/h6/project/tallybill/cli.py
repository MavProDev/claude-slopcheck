"""The command line."""

import argparse
import sys
from datetime import date
from pathlib import Path

from . import __version__
from .config import load_config
from .entries import in_period, read_entries
from .errors import BillError
from .invoice import build_invoice
from .ledger import Ledger
from .render import render
from .reports import by_client, invoice_list, register, unbilled_report
from .text import parse_day


def day(value):
    try:
        return parse_day(value)
    except BillError as error:
        raise argparse.ArgumentTypeError(str(error)) from None


def build_parser():
    parser = argparse.ArgumentParser(
        prog="tallybill", description="Turn time entries in a CSV file into numbered invoices."
    )
    parser.add_argument("--version", action="version", version=f"tallybill {__version__}")
    parser.add_argument("--config", default="tallybill.toml", help="config file (default: %(default)s)")
    parser.add_argument("--ledger", default="ledger.json", help="ledger file (default: %(default)s)")
    commands = parser.add_subparsers(dest="command", required=True)

    invoice = commands.add_parser("invoice", help="bill the open entries of a CSV file")
    add_selection(invoice)
    invoice.add_argument("--date", type=day, metavar="DAY", help="date of issue (default: today)")
    invoice.add_argument(
        "--group", action="store_true",
        help="combine the entries of a project and person; this changes how the "
             "invoice is laid out, never what the client pays",
    )
    invoice.add_argument("--format", choices=("text", "json"), default="text",
                         help="how to write the invoices (default: %(default)s)")
    invoice.add_argument("--out", type=Path, metavar="DIR",
                         help="write one file per invoice to this folder instead of printing")
    invoice.add_argument("--dry-run", action="store_true",
                         help="print what would be billed and write nothing")
    invoice.set_defaults(run=run_invoice)

    unbilled = commands.add_parser("unbilled", help="show open hours and their value per client")
    add_selection(unbilled)
    unbilled.set_defaults(run=run_unbilled)

    listing = commands.add_parser("list", help="list the invoices in the ledger")
    listing.add_argument("--overdue", action="store_true", help="only open invoices past their due date")
    listing.add_argument("--date", type=day, metavar="DAY", help="the day to compare with (default: today)")
    listing.set_defaults(run=run_list)

    show = commands.add_parser("show", help="print an invoice from the ledger again")
    show.add_argument("number")
    show.add_argument("--format", choices=("text", "json"), default="text")
    show.set_defaults(run=run_show)

    paid = commands.add_parser("paid", help="mark an open invoice as paid")
    paid.add_argument("number")
    paid.set_defaults(run=run_paid)

    void = commands.add_parser("void", help="cancel an open invoice and release its entries")
    void.add_argument("number")
    void.set_defaults(run=run_void)

    table = commands.add_parser("register", help="print all invoices as CSV")
    table.add_argument("--year", type=int, help="only invoices issued in this year")
    table.set_defaults(run=run_register)
    return parser


def add_selection(parser):
    parser.add_argument("entries", metavar="CSV", help="file with time entries")
    parser.add_argument("--client", help="only this client (id, name or alias)")
    parser.add_argument("--from", dest="first", type=day, metavar="DAY", help="first day to include")
    parser.add_argument("--until", dest="last", type=day, metavar="DAY", help="last day to include")


def select(args, config, ledger):
    """The entries the options ask for that are not on an invoice yet."""
    entries = in_period(read_entries(args.entries, config), args.first, args.last)
    if args.client is not None:
        client = config.find_client(args.client)
        if client is None:
            raise BillError(f"no client {args.client!r} in the config")
        entries = [entry for entry in entries if entry.client == client.id]
    return ledger.unbilled(entries)


def run_invoice(args, config, ledger):
    issued = args.date or date.today()
    invoices = []
    for client_id, entries in by_client(select(args, config, ledger)).items():
        number = ledger.take_number(config.prefix, issued)
        client = config.clients[client_id]
        invoice = build_invoice(number, client, entries, issued, group=args.group)
        ledger.record(invoice, entries)
        invoices.append(invoice)
    if not invoices:
        print("Nothing to bill.")
        return
    texts = {invoice.number: render(invoice, config, args.format) for invoice in invoices}
    if args.dry_run:
        print("\n".join(texts.values()), end="")
        return
    if args.out:
        write_files(args.out, texts, "json" if args.format == "json" else "txt")
        ledger.save()
        for invoice in invoices:
            print(f"{invoice.number}  {invoice.client}  {invoice.total} {config.currency}")
    else:
        ledger.save()
        print("\n".join(texts.values()), end="")


def write_files(folder, texts, suffix):
    try:
        folder.mkdir(parents=True, exist_ok=True)
        for number, text in texts.items():
            (folder / f"{number}.{suffix}").write_text(text, encoding="utf-8")
    except OSError as error:
        raise BillError(f"cannot write to {folder}: {error.strerror}") from None


def run_unbilled(args, config, ledger):
    print(unbilled_report(select(args, config, ledger), config), end="")


def run_list(args, config, ledger):
    today = args.date or date.today()
    print(invoice_list(ledger.invoices, today, config.currency, args.overdue), end="")


def run_show(args, config, ledger):
    print(render(ledger.find(args.number), config, args.format), end="")


def run_paid(args, config, ledger):
    ledger.mark_paid(args.number)
    ledger.save()
    print(f"{args.number} is paid.")


def run_void(args, config, ledger):
    ledger.void(args.number)
    ledger.save()
    print(f"{args.number} is void.")


def run_register(args, config, ledger):
    print(register(ledger.invoices, args.year), end="")


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        args.run(args, load_config(args.config), Ledger.load(args.ledger))
    except BillError as error:
        print(f"tallybill: {error}", file=sys.stderr)
        return 1
    return 0

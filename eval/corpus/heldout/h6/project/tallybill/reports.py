"""Overviews: open work, issued invoices, and the register for the accountant."""

import csv
import io

from .invoice import price_entries
from .text import format_hours, format_money

REGISTER_COLUMNS = (
    "number", "issued", "due", "client", "subtotal", "discount", "tax", "total", "status",
)


def by_client(entries):
    """Entries per client id, clients in alphabetical order."""
    groups = {}
    for entry in entries:
        groups.setdefault(entry.client, []).append(entry)
    return dict(sorted(groups.items()))


def unbilled_report(entries, config):
    """Hours and value of open work per client, before discount and tax."""
    rows = []
    for client_id, work in by_client(entries).items():
        lines = price_entries(work, config.clients[client_id])
        hours = format_hours(sum(line.minutes for line in lines))
        value = format_money(sum(line.amount for line in lines), config.currency)
        rows.append(f"{client_id:<20}{hours:>10}{value:>20}")
    return "\n".join(rows) + "\n" if rows else "Nothing to bill.\n"


def is_overdue(invoice, today):
    return invoice.status == "open" and invoice.due < today


def invoice_list(invoices, today, currency, overdue_only=False):
    rows = []
    for invoice in invoices:
        late = is_overdue(invoice, today)
        if overdue_only and not late:
            continue
        status = "overdue" if late else invoice.status
        total = format_money(invoice.total, currency)
        rows.append(
            f"{invoice.number:<16}{invoice.issued}  {invoice.client:<20}{total:>18}  {status}"
        )
    return "\n".join(rows) + "\n" if rows else "No invoices.\n"


def register(invoices, year=None):
    """A CSV table with one row per invoice, void ones included."""
    target = io.StringIO()
    writer = csv.DictWriter(
        target, REGISTER_COLUMNS, extrasaction="ignore", lineterminator="\n"
    )
    writer.writeheader()
    for invoice in invoices:
        if year is None or invoice.issued.year == year:
            writer.writerow(invoice.to_dict())
    return target.getvalue()

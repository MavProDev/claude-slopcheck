"""Invoices as text for people and as JSON for programs."""

import json

from .text import format_hours, format_money

WIDTH = 78


def render(invoice, config, style="text"):
    if style == "json":
        return render_json(invoice, config)
    return render_text(invoice, config)


def render_json(invoice, config):
    data = {**invoice.to_dict(), "currency": config.currency}
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def render_text(invoice, config):
    client = config.clients.get(invoice.client)
    title = f"INVOICE {invoice.number}"
    if invoice.status != "open":
        title += f"  ({invoice.status.upper()})"
    rows = [config.business, *config.address, "", title, ""]
    rows.append(f"To:      {client.name if client else invoice.client}")
    if client:
        rows.extend(f"         {part}" for part in client.address)
    rows += [f"Issued:  {invoice.issued}", f"Due:     {invoice.due}", ""]
    rows.append(line_row("Date", "Work", "Hours", "Rate", "Amount"))
    rows.append("-" * WIDTH)
    for line in invoice.lines:
        rows.append(line_row(
            str(line.day), f"{line.project} ({line.person})",
            format_hours(line.minutes), str(line.rate), format_money(line.amount),
        ))
        if line.note:
            rows.append(f"            {line.note}")
    rows.append("-" * WIDTH)
    rows += total_rows(invoice, config.currency)
    if config.footer:
        rows += ["", config.footer]
    return "\n".join(rows) + "\n"


def line_row(day, work, hours, rate, amount):
    return f"{day:<12}{work:<36}{hours:>8}{rate:>8}{amount:>14}"


def total_rows(invoice, currency):
    parts = [("Subtotal", invoice.subtotal)]
    if invoice.discount:
        parts.append(("Discount", -invoice.discount))
    if invoice.tax_rate:
        label = f"Tax {invoice.tax_rate.normalize():f}%"
        if any(line.exempt for line in invoice.lines):
            label += " (part exempt)"
        parts.append((label, invoice.tax))
    parts.append(("Total", invoice.total))
    return [f"{label:>54}{format_money(amount, currency):>24}" for label, amount in parts]

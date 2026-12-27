"""Building an invoice from the entries of one client."""

from dataclasses import asdict, dataclass, replace
from datetime import date, timedelta
from decimal import Decimal

from .durations import round_up
from .grouping import merge_entries
from .rates import rate_for
from .text import fold, to_cents


@dataclass(frozen=True)
class Line:
    day: date
    project: str
    person: str
    note: str
    minutes: int
    rate: int
    amount: Decimal
    exempt: bool


@dataclass(frozen=True)
class Invoice:
    number: str
    client: str
    issued: date
    due: date
    lines: tuple
    subtotal: Decimal
    discount: Decimal
    tax_rate: Decimal
    tax: Decimal
    total: Decimal
    status: str = "open"

    def to_dict(self):
        """Plain values for JSON: days as ISO text, amounts as decimal text."""
        data = asdict(self)
        data["lines"] = [plain(line) for line in data["lines"]]
        return plain(data)

    @classmethod
    def from_dict(cls, data):
        lines = tuple(
            Line(**{
                **line,
                "day": date.fromisoformat(line["day"]),
                "amount": Decimal(line["amount"]),
            })
            for line in data["lines"]
        )
        days = {key: date.fromisoformat(data[key]) for key in ("issued", "due")}
        amounts = {
            key: Decimal(data[key])
            for key in ("subtotal", "discount", "tax_rate", "tax", "total")
        }
        return cls(**{**data, **days, **amounts, "lines": lines})


def plain(data):
    return {
        key: str(value) if isinstance(value, (date, Decimal)) else value
        for key, value in data.items()
    }


def price(entry, client):
    rate = rate_for(client, entry.person, entry.day)
    return Line(
        day=entry.day,
        project=entry.project,
        person=entry.person,
        note=entry.note,
        minutes=entry.minutes,
        rate=rate,
        amount=to_cents(Decimal(rate * entry.minutes) / 60),
        exempt=fold(entry.project) in client.exempt,
    )


def price_entries(entries, client, group=False):
    """Invoice lines by day; each entry is rounded up before any are combined."""
    work = [
        replace(entry, minutes=round_up(entry.minutes, client.increment))
        for entry in sorted(entries, key=lambda entry: entry.day)
    ]
    if group:
        work = merge_entries(work, client)
    return tuple(price(entry, client) for entry in work)


def discount_on(subtotal, discount):
    if discount.percent:
        return to_cents(subtotal * discount.percent / 100)
    return min(subtotal, to_cents(discount.fixed))


def build_invoice(number, client, entries, issued, group=False):
    lines = price_entries(entries, client, group)
    subtotal = sum(line.amount for line in lines)
    discount = discount_on(subtotal, client.discount)
    taxable = sum(line.amount for line in lines if not line.exempt)
    base = taxable - discount * taxable / subtotal
    tax = to_cents(base * client.tax / 100)
    return Invoice(
        number=number,
        client=client.id,
        issued=issued,
        due=issued + timedelta(days=client.terms),
        lines=lines,
        subtotal=subtotal,
        discount=discount,
        tax_rate=client.tax,
        tax=tax,
        total=subtotal - discount + tax,
    )

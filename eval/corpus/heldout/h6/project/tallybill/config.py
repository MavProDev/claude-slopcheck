"""The TOML config: who sends the invoices, who receives them, on what terms."""

import tomllib
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from .errors import BillError
from .text import clean, fold

DEFAULT_TERMS = 30
DEFAULT_INCREMENT = 6
INCREMENTS = (6, 15, 30, 60)

BUSINESS_KEYS = {"name", "address", "currency", "prefix", "footer"}
CLIENT_KEYS = {
    "name", "address", "aliases", "increment", "tax", "terms",
    "discount", "exempt_projects", "rates",
}
RATE_KEYS = {"from", "hourly", "people"}


@dataclass(frozen=True)
class Discount:
    percent: Decimal = Decimal(0)
    fixed: Decimal = Decimal(0)


@dataclass(frozen=True)
class RateTable:
    start: date
    hourly: int
    people: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Client:
    id: str
    name: str
    address: tuple
    aliases: tuple
    increment: int
    tax: Decimal
    terms: int
    discount: Discount
    exempt: frozenset
    rates: tuple


@dataclass(frozen=True)
class Config:
    business: str
    address: tuple
    currency: str
    prefix: str
    footer: str
    clients: dict
    names: dict

    def find_client(self, name):
        """The client with this id, name or alias, or None."""
        return self.names.get(fold(name))


def load_config(path):
    try:
        with open(path, "rb") as source:
            data = tomllib.load(source)
    except OSError as error:
        raise BillError(f"cannot read config {path}: {error.strerror}") from None
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise BillError(f"{path}: {error}") from None
    return parse_config(data)


def parse_config(data):
    check_keys("config", data, {"business", "clients"})
    business = need_table("business", data.get("business", {}))
    check_keys("business", business, BUSINESS_KEYS)
    tables = need_table("clients", data.get("clients", {}))
    if not tables:
        raise BillError("config: no clients")
    clients = {key: parse_client(key, table) for key, table in tables.items()}
    return Config(
        business=need_text("business.name", business.get("name")),
        address=text_list("business.address", business.get("address", [])),
        currency=need_text("business.currency", business.get("currency", "EUR")),
        prefix=need_text("business.prefix", business.get("prefix", "INV")),
        footer=clean(str(business.get("footer", ""))),
        clients=clients,
        names=index_names(clients.values()),
    )


def parse_client(key, table):
    where = f"clients.{key}"
    need_table(where, table)
    check_keys(where, table, CLIENT_KEYS)
    increment = whole(f"{where}.increment", table.get("increment", DEFAULT_INCREMENT), least=1)
    if increment not in INCREMENTS:
        allowed = ", ".join(str(n) for n in INCREMENTS)
        raise BillError(f"{where}.increment: must be one of {allowed}")
    return Client(
        id=key,
        name=need_text(f"{where}.name", table.get("name", key)),
        address=text_list(f"{where}.address", table.get("address", [])),
        aliases=text_list(f"{where}.aliases", table.get("aliases", [])),
        increment=increment,
        tax=percentage(f"{where}.tax", table.get("tax", 0)),
        terms=whole(f"{where}.terms", table.get("terms", DEFAULT_TERMS), least=0),
        discount=parse_discount(f"{where}.discount", table.get("discount", 0)),
        exempt=frozenset(
            fold(name)
            for name in text_list(f"{where}.exempt_projects", table.get("exempt_projects", []))
        ),
        rates=parse_rates(f"{where}.rates", table.get("rates", [])),
    )


def parse_rates(where, tables):
    if not isinstance(tables, list) or not tables:
        raise BillError(f"{where}: at least one rate table is needed")
    rates = []
    for table in tables:
        need_table(where, table)
        check_keys(where, table, RATE_KEYS)
        start = table.get("from", date.min)
        if not isinstance(start, date) or isinstance(start, datetime):
            raise BillError(f"{where}.from: must be a date without quotes")
        people = need_table(f"{where}.people", table.get("people", {}))
        rates.append(RateTable(
            start=start,
            hourly=whole(f"{where}.hourly", table.get("hourly"), least=1),
            people={
                fold(name): whole(f"{where}.people.{name}", rate, least=1)
                for name, rate in people.items()
            },
        ))
    rates.sort(key=lambda rate: rate.start)
    if len({rate.start for rate in rates}) < len(rates):
        raise BillError(f"{where}: two rate tables start on the same day")
    return tuple(rates)


def parse_discount(where, value):
    """A discount is '10%' or an amount such as 50 or '49.50'."""
    text = clean(str(value))
    if text.endswith("%"):
        return Discount(percent=percentage(where, text[:-1]))
    return Discount(fixed=number(where, text))


def index_names(clients):
    names = {}
    for client in clients:
        for name in (client.id, client.name, *client.aliases):
            other = names.setdefault(fold(name), client)
            if other is not client:
                raise BillError(f"config: {name!r} names both {other.id} and {client.id}")
    return names


def check_keys(where, table, known):
    unknown = sorted(set(table) - known)
    if unknown:
        raise BillError(f"{where}: unknown setting {unknown[0]!r}")


def need_table(where, value):
    if not isinstance(value, dict):
        raise BillError(f"{where}: must be a table")
    return value


def need_text(where, value):
    if not isinstance(value, str) or not clean(value):
        raise BillError(f"{where}: must be a non-empty text")
    return clean(value)


def text_list(where, value):
    if not isinstance(value, list):
        raise BillError(f"{where}: must be a list of texts")
    return tuple(need_text(where, item) for item in value)


def whole(where, value, least):
    if not isinstance(value, int) or isinstance(value, bool) or value < least:
        raise BillError(f"{where}: must be a whole number, {least} or more")
    return value


def number(where, value):
    try:
        result = Decimal(str(value).strip())
    except InvalidOperation:
        raise BillError(f"{where}: not a number: {value!r}") from None
    if not result.is_finite() or result < 0:
        raise BillError(f"{where}: must be zero or more")
    return result


def percentage(where, value):
    result = number(where, value)
    if result > 100:
        raise BillError(f"{where}: must be 100 percent or less")
    return result

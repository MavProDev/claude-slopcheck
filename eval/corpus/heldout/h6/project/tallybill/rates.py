"""Which hourly rate applies to a person on a day."""

from .errors import BillError
from .text import fold


def rate_for(client, person, day):
    current = None
    for table in client.rates:
        if table.start <= day:
            current = table
    if current is None:
        raise BillError(f"{client.id}: no rate for {day}")
    return current.people.get(fold(person), current.hourly)

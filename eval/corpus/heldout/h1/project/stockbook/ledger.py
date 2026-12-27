"""The book: items, and every movement of stock in the order it was entered."""
from decimal import Decimal

from .errors import NotEnoughStock, StockError
from .models import ADJUST, ISSUE, RECEIVE, TRANSFER, Item, Movement
from .parsing import UNITS, clean_text, parse_code

DEFAULT_LOCATION = "MAIN"


class Ledger:
    def __init__(self):
        self.items = {}
        self.movements = []
        self.next_number = 1

    # Items

    def add_item(self, sku, name, unit="pcs", reorder=None):
        sku = parse_code(sku)
        name = clean_text(name)
        if sku in self.items:
            raise StockError(f"{sku} already exists")
        if not name:
            raise StockError("an item needs a name")
        if unit not in UNITS:
            raise StockError(f"unknown unit {unit!r}, use one of {', '.join(UNITS)}")
        self.items[sku] = Item(sku, name, unit, reorder)
        return self.items[sku]

    def item(self, sku):
        sku = parse_code(sku)
        if sku not in self.items:
            raise StockError(f"no item {sku}")
        return self.items[sku]

    def sorted_items(self):
        return [self.items[sku] for sku in sorted(self.items)]

    # Movements

    def receive(self, sku, quantity, cost, day, location=DEFAULT_LOCATION, note=""):
        self._require_positive(quantity)
        return self._record(day, RECEIVE, sku, quantity, location, cost=cost, note=note)

    def issue(self, sku, quantity, day, location=DEFAULT_LOCATION, note=""):
        self._require_positive(quantity)
        return self._record(day, ISSUE, sku, quantity, location, note=note)

    def adjust(self, sku, quantity, day, location=DEFAULT_LOCATION, note=""):
        """Correct the stock by a signed quantity."""
        if quantity == 0:
            raise StockError("an adjustment cannot be zero")
        return self._record(day, ADJUST, sku, quantity, location, note=note)

    def transfer(self, sku, quantity, day, source, target, note=""):
        self._require_positive(quantity)
        source = parse_code(source, "location")
        target = parse_code(target, "location")
        if source == target:
            raise StockError("a transfer needs two different locations")
        return self._record(day, TRANSFER, sku, quantity, source, to_location=target, note=note)

    def undo(self):
        """Take back the movement that was entered last."""
        if not self.movements:
            raise StockError("there is nothing to undo")
        return self.movements.pop()

    @staticmethod
    def _require_positive(quantity):
        if quantity <= 0:
            raise StockError("the quantity must be more than zero")

    def _record(self, day, kind, sku, quantity, location, to_location=None, cost=None, note=""):
        movement = Movement(
            number=self.next_number,
            day=day,
            kind=kind,
            sku=self.item(sku).sku,
            quantity=quantity,
            location=parse_code(location, "location"),
            to_location=to_location,
            cost=cost,
            note=clean_text(note),
        )
        self._require_stock(movement)
        self.movements.append(movement)
        self.next_number += 1
        return movement

    def _require_stock(self, new):
        """Refuse a movement that would leave its location short on any day."""
        if new.change(new.location) > 0:
            return
        running = Decimal(0)
        for movement in _by_day(self.movements + [new]):
            if movement.sku != new.sku:
                continue
            running += movement.change(new.location)
            if running < 0:
                raise NotEnoughStock(new.sku, new.location, movement.day)

    # Questions

    def in_order(self, sku=None, until=None):
        """Movements by day, and in the order of entry within a day."""
        return [
            m for m in _by_day(self.movements)
            if (sku is None or m.sku == sku) and (until is None or m.day <= until)
        ]

    def balance(self, sku, location=None, until=None):
        """Stock at one location, or in total, at the end of a day or now."""
        return sum((m.change(location) for m in self.in_order(sku, until)), Decimal(0))

    def locations(self):
        names = {m.location for m in self.movements}
        names.update(m.to_location for m in self.movements if m.to_location)
        return sorted(names)

    # Saved form

    def to_dict(self):
        return {
            "next_number": max((m.number for m in self.movements), default=0) + 1,
            "items": [item.to_dict() for item in self.sorted_items()],
            "movements": [movement.to_dict() for movement in self.movements],
        }

    @classmethod
    def from_dict(cls, data):
        book = cls()
        for entry in data["items"]:
            item = Item.from_dict(entry)
            book.items[item.sku] = item
        book.movements = [Movement.from_dict(entry) for entry in data["movements"]]
        book.next_number = int(data["next_number"])
        return book


def _by_day(movements):
    return sorted(movements, key=lambda m: m.day)

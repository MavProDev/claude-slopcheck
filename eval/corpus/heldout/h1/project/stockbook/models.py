"""The two kinds of record in a book: items and movements."""
from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

RECEIVE = "receive"
ISSUE = "issue"
ADJUST = "adjust"
TRANSFER = "transfer"
KINDS = (RECEIVE, ISSUE, ADJUST, TRANSFER)


@dataclass
class Item:
    sku: str
    name: str
    unit: str
    reorder: Optional[Decimal] = None

    def to_dict(self):
        return {
            "sku": self.sku,
            "name": self.name,
            "unit": self.unit,
            "reorder": None if self.reorder is None else str(self.reorder),
        }

    @classmethod
    def from_dict(cls, data):
        reorder = data["reorder"]
        return cls(
            sku=data["sku"],
            name=data["name"],
            unit=data["unit"],
            reorder=None if reorder is None else Decimal(reorder),
        )


@dataclass(frozen=True)
class Movement:
    number: int
    day: str
    kind: str
    sku: str
    quantity: Decimal
    location: str
    to_location: Optional[str] = None
    cost: Optional[Decimal] = None
    note: str = ""

    def change(self, location=None):
        """What this movement does to the stock at a location, or in total."""
        if self.kind == TRANSFER:
            if location is None:
                return Decimal(0)
            if location == self.location:
                return -self.quantity
            return self.quantity if location == self.to_location else Decimal(0)
        if location is not None and location != self.location:
            return Decimal(0)
        return -self.quantity if self.kind == ISSUE else self.quantity

    def to_dict(self):
        return {
            "number": self.number,
            "day": self.day,
            "kind": self.kind,
            "sku": self.sku,
            "quantity": str(self.quantity),
            "location": self.location,
            "to_location": self.to_location,
            "cost": None if self.cost is None else str(self.cost),
            "note": self.note,
        }

    @classmethod
    def from_dict(cls, data):
        if data["kind"] not in KINDS:
            raise ValueError(f"unknown kind {data['kind']!r}")
        cost = data["cost"]
        return cls(
            number=int(data["number"]),
            day=data["day"],
            kind=data["kind"],
            sku=data["sku"],
            quantity=Decimal(data["quantity"]),
            location=data["location"],
            to_location=data["to_location"],
            cost=None if cost is None else Decimal(cost),
            note=data["note"],
        )

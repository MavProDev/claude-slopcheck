"""The ledger: a JSON file that remembers invoices and what they billed."""

import json
import os

from .errors import BillError
from .invoice import Invoice

VERSION = 1


class Ledger:
    def __init__(self, path, data=None):
        self.path = path
        data = data or {}
        self.year = data.get("year")
        self.last = data.get("last", 0)
        self.invoices = [Invoice.from_dict(item) for item in data.get("invoices", [])]
        self.billed = dict(data.get("billed", {}))

    @classmethod
    def load(cls, path):
        """Read the ledger; a file that does not exist yet is an empty one."""
        try:
            with open(path, encoding="utf-8") as source:
                data = json.load(source)
        except FileNotFoundError:
            return cls(path)
        except OSError as error:
            raise BillError(f"cannot read ledger {path}: {error.strerror}") from None
        except ValueError:
            raise BillError(f"{path} is not a ledger") from None
        if not isinstance(data, dict) or data.get("version") != VERSION:
            raise BillError(f"{path} is not a ledger of version {VERSION}")
        return cls(path, data)

    def save(self):
        data = {
            "version": VERSION,
            "year": self.year,
            "last": self.last,
            "invoices": [invoice.to_dict() for invoice in self.invoices],
            "billed": self.billed,
        }
        partial = f"{self.path}.tmp"
        try:
            with open(partial, "w", encoding="utf-8") as target:
                json.dump(data, target, indent=1, ensure_ascii=False)
                target.write("\n")
            os.replace(partial, self.path)
        except OSError as error:
            raise BillError(f"cannot write ledger {self.path}: {error.strerror}") from None

    def take_number(self, prefix, issued):
        """The next free number for an invoice issued on this day."""
        if self.year != issued.year:
            self.year = issued.year
            self.last = 0
        self.last += 1
        return f"{prefix}-{issued.year}-{self.last:03d}"

    def unbilled(self, entries):
        return [entry for entry in entries if entry.fingerprint not in self.billed]

    def record(self, invoice, entries):
        self.invoices.append(invoice)
        for entry in entries:
            self.billed[entry.fingerprint] = invoice.number

    def find(self, number):
        for invoice in self.invoices:
            if invoice.number == number:
                return invoice
        raise BillError(f"no invoice {number}")

    def mark_paid(self, number):
        self._change_status(number, "paid")

    def void(self, number):
        """Cancel an open invoice and make its entries billable again."""
        self._change_status(number, "void")
        self.billed = {
            fingerprint: holder
            for fingerprint, holder in self.billed.items()
            if holder != number
        }

    def _change_status(self, number, status):
        invoice = self.find(number)
        if invoice.status != "open":
            raise BillError(f"{number} is already {invoice.status}")
        index = self.invoices.index(invoice)
        self.invoices[index] = Invoice(**{**vars(invoice), "status": status})

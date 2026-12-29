"""Split a shared bill in whole cents."""
from tally.bill import read_bill
from tally.shares import settle, split

__all__ = ["read_bill", "settle", "split"]

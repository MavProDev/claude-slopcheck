"""What the stock is worth, first in first out."""
from collections import deque
from decimal import ROUND_HALF_UP, Decimal

from .models import RECEIVE, TRANSFER

CENT = Decimal("0.01")


def layers(book, sku, until=None):
    """The receipts that are still in stock, oldest first, as [quantity, cost]."""
    stock = deque()
    last_cost = Decimal(0)
    for movement in book.in_order(sku, until):
        if movement.kind == TRANSFER:
            continue
        if movement.kind == RECEIVE:
            last_cost = movement.cost
        change = movement.change()
        if change > 0:
            stock.append([change, last_cost])
        else:
            _take(stock, -change)
    return list(stock)


def _take(stock, quantity):
    while quantity > 0:
        oldest = stock[0]
        used = min(oldest[0], quantity)
        oldest[0] -= used
        quantity -= used
        if oldest[0] == 0:
            stock.popleft()


def item_value(book, sku, until=None):
    value = sum((quantity * cost for quantity, cost in layers(book, sku, until)), Decimal(0))
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def stock_value(book, until=None):
    """Rows of (item, quantity, value) for everything in stock, and the total."""
    rows = []
    for item in book.sorted_items():
        quantity = book.balance(item.sku, until=until)
        if quantity:
            rows.append((item, quantity, item_value(book, item.sku, until)))
    return rows, sum((value for _, _, value in rows), Decimal("0.00"))

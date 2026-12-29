"""Errors that are shown to the user as one line."""


class StockError(Exception):
    """The request was refused; the message says why."""


class NotEnoughStock(StockError):
    def __init__(self, sku, location, day):
        super().__init__(f"not enough {sku} at {location} on {day}")
        self.sku = sku
        self.location = location
        self.day = day

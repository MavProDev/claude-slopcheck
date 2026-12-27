"""The one exception the command line turns into a message."""


class BillError(Exception):
    """A problem the user can fix: bad input, bad config, wrong invoice number."""

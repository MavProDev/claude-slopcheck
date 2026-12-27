"""Combining entries for invoices that should stay short."""

from dataclasses import replace

from .rates import rate_for
from .text import fold


def merge_entries(entries, client):
    """Add up the entries of each project, person and rate, in order of appearance.

    The result carries the day of the first entry and no note.
    """
    merged = {}
    for entry in entries:
        rate = rate_for(client, entry.person, entry.day)
        key = (fold(entry.project), fold(entry.person), rate)
        if key in merged:
            total = merged[key].minutes + entry.minutes
            merged[key] = replace(merged[key], minutes=total)
        else:
            merged[key] = replace(entry, note="")
    return list(merged.values())

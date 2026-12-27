"""Combining entries for invoices that should stay short."""

from dataclasses import replace

from .text import fold


def merge_entries(entries):
    """Add up the entries of each project and person, in order of appearance.

    The result carries the day of the first entry and no note.
    """
    merged = {}
    for entry in entries:
        key = (fold(entry.project), fold(entry.person))
        if key in merged:
            total = merged[key].minutes + entry.minutes
            merged[key] = replace(merged[key], minutes=total)
        else:
            merged[key] = replace(entry, note="")
    return list(merged.values())

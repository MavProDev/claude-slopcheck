"""Reading time entries from a CSV export."""

import csv
import hashlib
from collections import Counter
from dataclasses import dataclass
from datetime import date

from .durations import parse_duration
from .errors import BillError
from .text import clean, fold, parse_day

REQUIRED = ("date", "client", "project", "person", "duration")
YES = {"", "yes", "y", "true", "1"}
NO = {"no", "n", "false", "0"}


@dataclass(frozen=True)
class Entry:
    day: date
    client: str
    project: str
    person: str
    minutes: int
    note: str = ""
    fingerprint: str = ""


def read_entries(path, config):
    """All billable entries of the file, in file order."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as source:
            return parse_entries(source, config)
    except OSError as error:
        raise BillError(f"cannot read {path}: {error.strerror}") from None
    except (UnicodeDecodeError, csv.Error) as error:
        raise BillError(f"{path}: {error}") from None


def parse_entries(source, config):
    reader = csv.DictReader(source)
    reader.fieldnames = [fold(name) for name in reader.fieldnames or []]
    missing = [name for name in REQUIRED if name not in reader.fieldnames]
    if missing:
        raise BillError(f"missing column: {', '.join(missing)}")
    entries = []
    seen = Counter()
    for row in reader:
        try:
            if not is_billable(row.get("billable")):
                continue
            client = config.find_client(row["client"])
            if client is None:
                raise BillError(f"unknown client {clean(row['client'])!r}")
            entry = parse_row(row, client)
        except BillError as error:
            raise BillError(f"line {reader.line_num}: {error}") from None
        slot = (entry.client, entry.day, entry.project, entry.person)
        entries.append(with_fingerprint(entry, seen[slot]))
        seen[slot] += 1
    return entries


def parse_row(row, client):
    project = clean(row["project"])
    person = clean(row["person"])
    if not project or not person:
        raise BillError("project and person must be filled in")
    return Entry(
        day=parse_day(row["date"]),
        client=client.id,
        project=project,
        person=person,
        minutes=parse_duration(row["duration"] or ""),
        note=clean(row.get("note")),
    )


def is_billable(value):
    answer = fold(value)
    if answer in YES:
        return True
    if answer in NO:
        return False
    raise BillError(f"billable must be yes or no, not {value!r}")


def with_fingerprint(entry, repeat):
    """Identify an entry by its content, and by `repeat` among look-alikes."""
    parts = (
        entry.day.isoformat(), entry.client, entry.project, entry.person,
        str(entry.minutes), entry.note, str(repeat),
    )
    digest = hashlib.sha256("\x1f".join(parts).encode()).hexdigest()
    return Entry(
        entry.day, entry.client, entry.project, entry.person,
        entry.minutes, entry.note, digest[:24],
    )


def in_period(entries, first=None, last=None):
    """The entries from the first to the last day, both included."""
    return [
        entry for entry in entries
        if (first is None or entry.day >= first) and (last is None or entry.day <= last)
    ]

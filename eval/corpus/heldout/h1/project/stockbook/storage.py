"""Read and write the book as one JSON file."""
import json
import os
import shutil
from pathlib import Path

from .errors import StockError
from .ledger import DEFAULT_LOCATION, Ledger

VERSION = 2


def load(path):
    """Read a book. A file that does not exist yet is an empty book."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return Ledger()
    except UnicodeDecodeError:
        raise StockError(f"{path} is not a stock book") from None
    try:
        data = json.loads(text)
        version = data["version"]
        if version == 1:
            data = _from_version_1(data)
        elif version != VERSION:
            raise StockError(f"{path} was written by another version of stockbook ({version})")
        return Ledger.from_dict(data)
    except (KeyError, TypeError, ValueError, ArithmeticError, AttributeError):
        raise StockError(f"{path} is damaged or not a stock book") from None


def save(book, path):
    """Replace the file in one step, keeping the previous one as a backup."""
    path = Path(os.path.realpath(path))
    data = {"version": VERSION, **book.to_dict()}
    text = json.dumps(data, indent=1, ensure_ascii=False) + "\n"
    tmp = path.with_name(path.name + ".tmp")
    if path.exists():
        shutil.copy2(path, backup_path(path))
    try:
        with open(tmp, "w", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)
    except OSError:
        tmp.unlink(missing_ok=True)
        raise


def backup_path(path):
    path = Path(path)
    return path.with_name(path.name + ".bak")


def _from_version_1(data):
    """Version 1 had one location, no transfers and no reorder levels."""
    movements = [
        {**entry, "location": DEFAULT_LOCATION, "to_location": None}
        for entry in data["movements"]
    ]
    return {
        "next_number": max((entry["number"] for entry in movements), default=0) + 1,
        "items": [{**entry, "reorder": None} for entry in data["items"]],
        "movements": movements,
    }

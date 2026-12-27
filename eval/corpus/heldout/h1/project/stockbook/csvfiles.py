"""Shared handling of CSV files with a header line."""
import csv

from .errors import StockError


def read_rows(path, required, optional=()):
    """Return (line number, row) pairs. Every known column is present in each row."""
    try:
        with open(path, encoding="utf-8-sig", newline="") as stream:
            reader = csv.reader(stream, strict=True)
            header = [name.strip().lower() for name in next(reader, [])]
            _check_header(path, header, required)
            rows = []
            for cells in reader:
                if not any(cell.strip() for cell in cells):
                    continue
                if len(cells) > len(header):
                    raise StockError(f"{path}, line {reader.line_num}: too many columns")
                given = dict(zip(header, (cell.strip() for cell in cells)))
                row = {name: given.get(name, "") for name in (*required, *optional)}
                rows.append((reader.line_num, row))
            return rows
    except UnicodeDecodeError:
        raise StockError(f"{path} is not UTF-8 text") from None
    except csv.Error as error:
        raise StockError(f"{path}, line {reader.line_num}: {error}") from None


def _check_header(path, header, required):
    missing = [name for name in required if name not in header]
    if missing:
        raise StockError(f"{path}: missing column {', '.join(missing)}")
    if len(set(header)) != len(header):
        raise StockError(f"{path}: a column occurs twice")


def write_rows(stream, header, rows):
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)


def at_line(path, line, error):
    """The same refusal, with the place in the file in front."""
    return StockError(f"{path}, line {line}: {error}")

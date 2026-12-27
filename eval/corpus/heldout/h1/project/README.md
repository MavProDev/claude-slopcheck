# stockbook

A stock ledger for a small warehouse. It keeps items, records what comes in and
goes out, and tells you what is on the shelves and what it is worth. Everything
is in one JSON file. It needs Python 3.9 or later and nothing else.

## A first look

```
$ python3 -m stockbook add BOLT-M8 "Bolt M8x40" --reorder 100
Added BOLT-M8.
$ python3 -m stockbook receive BOLT-M8 500 --cost 0.12 --date 2024-03-01
Recorded #1. BOLT-M8 in stock: 500 pcs.
$ python3 -m stockbook issue BOLT-M8 420 --date 2024-03-04 --note "order 1881"
Recorded #2. BOLT-M8 in stock: 80 pcs.
$ python3 -m stockbook low
SKU      NAME        STOCK  REORDER  UNIT
BOLT-M8  Bolt M8x40     80      100  pcs
$ python3 -m stockbook value
SKU      NAME        QUANTITY  UNIT  VALUE
BOLT-M8  Bolt M8x40        80  pcs    9.60
TOTAL                                 9.60
```

The book is `stock.json` in the current folder. Use `--file` before the command,
or the variable `STOCKBOOK_FILE`, for another place; `--file` wins. The file is
created by the first command that changes something.

## How it works

- **Items** have a SKU, a name, a unit (`pcs`, `box`, `kg`, `m` or `l`) and, if
  you like, a reorder level. SKUs and locations can be typed in any case; they
  are kept in capitals.
- **Quantities** have up to three decimals. Items in `pcs` or `box` only take
  whole quantities, whether you type them or read them from a file.
- **Movements** are receipts, issues, adjustments and transfers. Each has a day,
  today unless you say otherwise. An earlier day is fine, a later one is refused.
- **Stock never goes below zero.** A movement is refused if it would leave its
  location short on its own day or on any day after it.
- **Value** is first in, first out: goods leave at the cost of the oldest
  receipt that is still in stock, going by the day of the movements. Goods added
  by an adjustment get the cost of the latest receipt before it, or zero if there
  was none.

The book is meant for one person at a time. There is no locking.

## More

- [docs/commands.md](docs/commands.md): every command
- [docs/csv.md](docs/csv.md): deliveries, count sheets and exports
- [docs/file-format.md](docs/file-format.md): the saved file

## Tests

```
python3 -m unittest discover -s tests
```

**Verdict:** Mostly, but not in four places where the command reports success and the result is wrong. The worst is `count apply --date`: entering a count late compares it with today's stock, so it writes a false correction into the book. The 43 tests pass and catch none of the four.

| Claim | Where it's made | Result | Would a test notice? |
|---|---|---|---|
| A count entered later with `--date` corrects the book as of that day | docs/csv.md:39 | broken (finding 1) | no |
| A movement number is never given out twice, even after `undo` | docs/file-format.md:18 | broken (finding 2) | no (its test never saves the book) |
| `pcs` and `box` take whole quantities only, typed or from a file | README.md:36 | broken for `import` (finding 3); held for typed `issue` | no for `import` |
| `history --limit N` shows the N most recent | docs/commands.md:41 | broken (finding 4) | no |
| If writing fails, the book is as it was | docs/file-format.md:33 | held: blocked `.tmp` file, file-size limit of zero | no (finding 5) |
| `low` lists items at or below the reorder level | docs/commands.md:40 | held: one below, exactly at, one above | no for "exactly at" (finding 6) |
| Stock never goes below zero, on its day or later | README.md:40 | held: over-issue by command; earlier-day, transfer and adjustment cases by the suite | yes |
| Value is first in, first out by day | README.md:42 | held: README example, a receipt entered late, transfers and adjustments (last two by the suite) | yes |

### 1. A count entered later is compared with today's stock, not the stock on the day of the count
- Where: `stockbook/stocktake.py:37`
- Status: proved
- Harm: anyone who enters a count after later movements gets a false adjustment. Here the shelf matched the book exactly (100), yet 30 m that don't exist were added.
- Proof, from the project's root:
```sh
export PYTHONDONTWRITEBYTECODE=1; D=$(mktemp -d); s() { python3 -m stockbook --file "$D/b.json" "$@"; }
s add WIRE Wire --unit m; s receive WIRE 100 --cost 1 --date 2024-01-01; s issue WIRE 30 --date 2024-01-10
printf 'sku,location,counted\nWIRE,MAIN,100\n' > "$D/c.csv"
s count apply "$D/c.csv" --date 2024-01-05; s stock --as-of 2024-01-05; rm -r "${D:?}"
```
- Shows: `WIRE  Wire  MAIN           130  m`
- Should show: no correction, and 100 m on 2024-01-05
- Fix: use `book.balance(sku, location, day)`, and add a test with a movement after the count day.

### 2. After `undo`, the next command gives out the same movement number again
- Where: `stockbook/ledger.py:126`. Saving recalculates `next_number` from the remaining movements. `tests/test_ledger.py:69` looks like it covers this, but stays in memory and never saves.
- Status: proved
- Harm: two delivery notes can carry the same number, which the docs call safe to write down.
- Proof, from the project's root:
```sh
export PYTHONDONTWRITEBYTECODE=1; D=$(mktemp -d); s() { python3 -m stockbook --file "$D/b.json" "$@"; }
s add BOLT Bolt; s receive BOLT 10 --cost 1 --date 2024-01-01; s issue BOLT 1 --date 2024-01-02 --note "note A"
s undo; s issue BOLT 5 --date 2024-01-03 --note "note B"; rm -r "${D:?}"
```
- Shows: `Recorded #2. BOLT in stock: 5 pcs.` (after `Took back #2: issue BOLT.`)
- Should show: `Recorded #3.`
- Fix: save `self.next_number`, and make the test save and reload.

### 3. `import` accepts fractions of items counted in whole pieces
- Where: `stockbook/importer.py:24`. It never calls `require_whole`, which typed commands and count sheets do.
- Status: proved
- Harm: a typo in a delivery file is reported as received and leaves impossible stock.
- Proof, from the project's root:
```sh
export PYTHONDONTWRITEBYTECODE=1; D=$(mktemp -d); s() { python3 -m stockbook --file "$D/b.json" "$@"; }
s add BOLT Bolt; printf 'sku,quantity,cost\nBOLT,2.5,1\n' > "$D/d.csv"
s import "$D/d.csv"; s stock; rm -r "${D:?}"
```
- Shows: `BOLT  Bolt  MAIN           2.5  pcs`
- Should show: a refusal naming line 2, with nothing recorded
- Fix: `quantity = require_whole(parse_quantity(row["quantity"]), item)`

### 4. `history --limit N` shows the oldest N movements, not the most recent
- Where: `stockbook/reports.py:68`
- Status: proved
- Harm: anyone checking the latest movements sees the earliest ones, with no hint that newer ones were left out.
- Proof, from the project's root:
```sh
export PYTHONDONTWRITEBYTECODE=1; D=$(mktemp -d); s() { python3 -m stockbook --file "$D/b.json" "$@"; }
s add BOLT Bolt; for d in 1 2 3; do s receive BOLT $d --cost 1 --date 2024-01-0$d; done
s history --limit 1; rm -r "${D:?}"
```
- Shows: ` 1  2024-01-01  receive  BOLT         1  MAIN`
- Should show: movement 3, of 2024-01-03
- Fix: `movements[-limit:]`, plus a test for `limit`.

### 5. The failed-save test passes even when a failed save changes the book
- Where: `tests/test_storage.py:47`. It makes `json.dumps` fail, which happens before any file is opened. The code itself is correct today.
- Status: proved
- Harm: someone could remove the safe save and the suite would stay green.
- Proof, from the project's root (writes straight to the book in a copy):
```sh
export PYTHONDONTWRITEBYTECODE=1; D=$(mktemp -d); cp -R stockbook tests "$D"; (cd "$D" &&
sed 's/open(tmp, "w"/open(path, "w"/; s/os.replace(tmp, path)/pass/' stockbook/storage.py > new && ! cmp -s new stockbook/storage.py && mv new stockbook/storage.py &&
python3 -m stockbook --file b.json add BOLT Bolt && python3 -m stockbook --file b.json receive BOLT 5 --cost 1 --date 2024-01-01 &&
{ python3 -c 'import sys
from unittest import mock
from stockbook.cli import main
with mock.patch("os.fsync", side_effect=OSError("disk full")):
    sys.exit(main(["--file", "b.json", "issue", "BOLT", "1", "--date", "2024-01-02"]))' 2>&1; python3 -m stockbook --file b.json stock
python3 -m unittest discover -s tests 2>&1; echo "suite exit $?"; }); rm -r "${D:?}"
```
- Shows: `stockbook: disk full`, then `BOLT  Bolt  MAIN             4  pcs` (it was 5), then `suite exit 0`
- Should show: a failing suite once the book is changed by a failed save
- Fix: make `os.fsync` or `os.replace` fail in the test instead of `json.dumps`.

### 6. The test for "down to its level" never tests stock exactly at the level
- Where: `tests/test_reports.py:17`. The level is 12 and the stock is 10. The code itself is correct today.
- Status: proved
- Harm: changing `<=` to `<` would drop items from the order list exactly when they reach their level, unnoticed.
- Proof, from the project's root (makes that change in a copy):
```sh
export PYTHONDONTWRITEBYTECODE=1; D=$(mktemp -d); cp -R stockbook tests "$D"; (cd "$D" &&
sed 's/total <= item.reorder/total < item.reorder/' stockbook/reports.py > new && ! cmp -s new stockbook/reports.py && mv new stockbook/reports.py &&
python3 -m stockbook --file b.json add BOLT Bolt --reorder 10 && python3 -m stockbook --file b.json receive BOLT 10 --cost 1 --date 2024-01-01 &&
python3 -m stockbook --file b.json low && python3 -m unittest discover -s tests 2>&1; echo "suite exit $?"); rm -r "${D:?}"
```
- Shows: `Nothing to order.` and `suite exit 0`
- Should show: a failing suite
- Fix: issue 18 instead of 20 in the test, so the stock is exactly 12.

**Not covered:**
- Python 3.9 (only 3.13 was run), Windows, power loss, and two people using one book.
- Not ranked among the 8 claims, but these worked when run once: the README example, exit statuses 0/1/2, `--file` over `STOCKBOOK_FILE`, reading and upgrading a version 1 file, and a bad delivery line leaving the book unchanged.
- Two things seen but not counted as findings:
  - With the file-size limit at zero, the failed save left the book intact but emptied `stock.json.bak`.
  - A CSV header with two or more empty trailing columns is refused with "a column occurs twice", although the docs say unlisted columns are ignored.

The project's files match the hashes taken before the run, and the scratch copy is deleted.

```json
[
  {"file": "stockbook/stocktake.py", "line": 37, "problem": "`count apply --date` compares the count with the current stock instead of the stock on the day of the count, so a count entered after later movements records a false adjustment.", "evidence": "Receive 100 on 2024-01-01, issue 30 on 2024-01-10, apply a count of 100 with --date 2024-01-05: prints 'WIRE at MAIN: +30', and stock --as-of 2024-01-05 shows 130 instead of 100. The suite has no test for it."},
  {"file": "stockbook/ledger.py", "line": 126, "problem": "Saving recalculates next_number from the remaining movements, so a number taken back with undo is given out again by the next command, against docs/file-format.md:18.", "evidence": "CLI: 'Took back #2: issue BOLT.' is followed by 'Recorded #2. BOLT in stock: 5 pcs.' tests/test_ledger.py:69 only checks this in memory, without saving, so it passes."},
  {"file": "stockbook/importer.py", "line": 24, "problem": "CSV import never applies the whole-quantity rule, so fractional quantities of pcs or box items are accepted although README.md:36 says they are refused from files too.", "evidence": "Importing 'BOLT,2.5,1' for a pcs item prints 'Received 1 lines.' and stock shows '2.5  pcs'."},
  {"file": "stockbook/reports.py", "line": 68, "problem": "`history --limit N` returns the oldest N movements instead of the N most recent ones, because it slices movements[:limit].", "evidence": "With receipts on 2024-01-01, -02 and -03, `history --limit 1` shows movement 1 of 2024-01-01. No test uses limit."},
  {"file": "tests/test_storage.py", "line": 47, "problem": "The failed-save test makes json.dumps fail before any file is opened, so it still passes when saving is changed to overwrite the book in place.", "evidence": "With save writing directly to the book and os.fsync failing, the command says 'stockbook: disk full' but stock drops from 5 to 4, and the full suite still exits 0. The current save code is correct."},
  {"file": "tests/test_reports.py", "line": 17, "problem": "The test named for an item 'down to its level' uses stock 10 against level 12, so it does not notice if items exactly at the reorder level stop being listed.", "evidence": "Changing <= to < in low_items makes `low` print 'Nothing to order.' at stock 10 and level 10, and the full suite still exits 0. The current code is correct."}
]
```
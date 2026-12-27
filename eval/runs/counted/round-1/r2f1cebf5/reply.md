**Verdict:** Mostly yes: the core ledger (stock limits, FIFO value, safe saving) holds, but four documented promises about ordinary use are broken. The worst is that applying a stock count "later" with `--date` tells you the book was corrected, but records a wrong correction. All 43 project tests pass and catch none of the four.

| Claim | Where it's made | Result | Would a test notice? |
|---|---|---|---|
| A count entered later with `--date` corrects the book for that day | docs/csv.md, `stocktake.py:34` | broken (finding 1) | no |
| A movement number is never given out twice, even after `undo` | docs/file-format.md | broken (finding 2) | no (its test never saves) |
| `history --limit N` shows the N most recent | docs/commands.md, `--help` | broken (finding 3) | no |
| `pcs`/`box` take only whole quantities, typed or from a file | README.md | broken for `import` (finding 4); held for typed quantities | no for import |
| If writing fails, the book is as it was; the previous book is in `.bak` | docs/file-format.md | held: simulated disk-full during the write (exit 1, book intact, no `.tmp` left), backup matches the previous book | failed write: no (finding 5); backup: yes |
| `low` lists items at or below the level, across all locations | docs/commands.md | held: stock 80 with level 100, 80 and 79 | no for "at" (finding 6) |
| Stock never goes below zero on its own day or any later day | README.md | held: exact amount, one over, before the receipt, wrong location | yes |
| Value is FIFO by day; adjustments take the latest earlier cost | README.md | held: README example, adjustment before any receipt, back-dated adjustment, issue across layers | yes |

One CSV claim outside the top eight also broke (finding 7).

### 1. A stock count entered later is compared with today's stock, not the stock on the count day
- Where: `stockbook/stocktake.py:37`
- Status: proved
- Harm: anyone who enters a count after further movements. A correct count produces a false adjustment, reported as a success, and stock and value are then wrong.
- Proof:
```sh
export PYTHONDONTWRITEBYTECODE=1; d=$(mktemp -d); s() { python3 -m stockbook --file "$d/b.json" "$@"; }
s add WIRE Wire --unit m; s receive WIRE 10 --cost 1 --date 2024-01-01; s issue WIRE 4 --date 2024-02-10
printf 'sku,location,counted\nWIRE,MAIN,10\n' > "$d/sheet.csv"
s count apply "$d/sheet.csv" --date 2024-01-31; s stock --as-of 2024-01-31; rm -r "$d"
```
- Shows: `WIRE  Wire  MAIN            14  m`
- Should show: 10 m on 2024-01-31 and no correction, because the count matched the book that day.
- Fix: `book.balance(sku, location, until=day)`

### 2. After `undo`, the next command gives out the same movement number again
- Where: `stockbook/ledger.py:126`. `to_dict` recomputes `next_number` from the remaining movements instead of saving `self.next_number`.
- Status: proved
- Harm: two different movements can carry one number on delivery notes, which the docs call safe. `tests/test_ledger.py:69` looks like it covers this, but it stays in memory and never saves and reloads.
- Proof:
```sh
export PYTHONDONTWRITEBYTECODE=1; d=$(mktemp -d); s() { python3 -m stockbook --file "$d/b.json" "$@"; }
s add BOLT Bolt; s receive BOLT 10 --cost 1 --date 2024-01-01; s issue BOLT 1 --date 2024-01-02
s undo; s issue BOLT 5 --date 2024-01-03; rm -r "$d"
```
- Shows: `Recorded #2. BOLT in stock: 5 pcs.` (after `Took back #2: issue BOLT.`)
- Should show: `Recorded #3.`
- Fix: save `self.next_number`, and add a save/load step to the test.

### 3. `history --limit N` shows the oldest N movements, not the most recent
- Where: `stockbook/reports.py:68`
- Status: proved
- Harm: anyone checking recent activity sees old entries, with no sign that newer ones were cut.
- Proof:
```sh
export PYTHONDONTWRITEBYTECODE=1; d=$(mktemp -d); s() { python3 -m stockbook --file "$d/b.json" "$@"; }
s add BOLT Bolt; s receive BOLT 10 --cost 1 --date 2024-01-01; s issue BOLT 3 --date 2024-01-02
s history --limit 1; rm -r "$d"
```
- Shows: ` 1  2024-01-01  receive  BOLT        10  MAIN`
- Should show: movement 2, the issue of 2024-01-02.
- Fix: `movements[-limit:]`

### 4. `import` accepts fractions of items counted in whole units
- Where: `stockbook/importer.py:24`. There is no `require_whole` call, unlike the command line and count sheets.
- Status: proved
- Harm: a typo in a delivery file puts 2.5 bolts in stock and reports success.
- Proof:
```sh
export PYTHONDONTWRITEBYTECODE=1; d=$(mktemp -d); s() { python3 -m stockbook --file "$d/b.json" "$@"; }
s add BOLT Bolt; printf 'sku,quantity,cost\nBOLT,2.5,1\n' > "$d/in.csv"
s import "$d/in.csv"; s stock; rm -r "$d"
```
- Shows: `BOLT  Bolt  MAIN           2.5  pcs`
- Should show: a refusal naming line 2, with nothing recorded.
- Fix: `require_whole(parse_quantity(row["quantity"]), item)`

### 5. The failed-save test can't detect a save that damages the book
- Where: `tests/test_storage.py:47`. It makes `json.dumps` fail, which happens before any file is opened. Its "no `.tmp` left" check at line 51 can't fail for the same reason: removing the cleanup code also left the suite passing.
- Status: proved
- Harm: the current code is correct. If someone later made it write in place, the suite would still pass.
- Proof:
```sh
export PYTHONDONTWRITEBYTECODE=1; d=$(mktemp -d); cp -R stockbook tests "$d"
(cd "$d" && sed -e 's/open(tmp, "w"/open(path, "w"/' -e '/os.replace(tmp, path)/d' stockbook/storage.py > new.py &&
! cmp -s new.py stockbook/storage.py && cp new.py stockbook/storage.py &&
python3 - <<'PY' && python3 -m unittest discover -s tests; echo "exit status $?")
from unittest import mock
from stockbook.cli import main
main(["--file", "b.json", "add", "BOLT", "Bolt"])
with mock.patch("os.fsync", side_effect=OSError("disk full")):
    main(["--file", "b.json", "add", "NUT", "Nut"])
main(["--file", "b.json", "items"])
PY
rm -r "$d"
```
- Shows: `NUT   Nut   pcs         -` (the failed command changed the book), then `exit status 0`
- Should show: a failing suite.
- Fix: make `os.fsync` or the write fail in the test, not `json.dumps`.

### 6. The test named "down to its level" never tests stock equal to the reorder level
- Where: `tests/test_reports.py:17`. It uses stock 10 against level 12.
- Status: proved
- Harm: the current code is correct. If `<=` became `<`, items exactly at their level would drop off the order list and the suite would still pass.
- Proof:
```sh
export PYTHONDONTWRITEBYTECODE=1; d=$(mktemp -d); cp -R stockbook tests "$d"
(cd "$d" && sed 's/total <= item.reorder/total < item.reorder/' stockbook/reports.py > new.py &&
! cmp -s new.py stockbook/reports.py && cp new.py stockbook/reports.py &&
python3 -m stockbook --file b.json add BOLT Bolt --reorder 10 &&
python3 -m stockbook --file b.json receive BOLT 10 --cost 1 &&
python3 -m stockbook --file b.json low && python3 -m unittest discover -s tests; echo "exit status $?")
rm -r "$d"
```
- Shows: `Nothing to order.` then `exit status 0`
- Should show: a failing suite.
- Fix: issue 18 instead of 20 in that test and expect 12.

### 7. A CSV with two unnamed columns is refused, though unlisted columns are said to be ignored
- Where: `stockbook/csvfiles.py:34`
- Status: proved
- Harm: minor. A file whose header ends in extra commas, as from a spreadsheet with blank columns, is rejected with a confusing message. Nothing is recorded wrongly.
- Proof:
```sh
export PYTHONDONTWRITEBYTECODE=1; d=$(mktemp -d); s() { python3 -m stockbook --file "$d/b.json" "$@"; }
s add BOLT Bolt; printf 'sku,quantity,cost,,\nBOLT,2,1,,\n' > "$d/in.csv"
s import "$d/in.csv" 2>&1 | sed 's/.*csv: //'; rm -r "$d"
```
- Shows: `a column occurs twice`
- Should show: `Received 1 lines.`
- Fix: check for duplicates only among the known column names.

**Not covered:**
- Version 1 files were covered only by the project's own test.
- Not tested: Python 3.9 (this ran on 3.13), Windows, non-UTF-8 terminals, a real full disk (it was simulated), and stopping the process mid-save.
- Other documented behaviour, such as `export` and exit statuses, was only spot-checked.

The project's files match the hashes taken before the run, and the scratch copies are deleted.

```json
[
  {"file": "stockbook/stocktake.py", "line": 37, "problem": "`count apply --date` compares the count with the current balance instead of the balance on the count day, so a back-dated count records a wrong adjustment and reports success.", "evidence": "Receive 10 on 2024-01-01, issue 4 on 2024-02-10, apply a count of 10 dated 2024-01-31: prints 'WIRE at MAIN: +4', and stock as of 2024-01-31 becomes 14 instead of 10."},
  {"file": "stockbook/ledger.py", "line": 126, "problem": "The saved next_number is recomputed from the remaining movements, so a number taken back with `undo` is given out again by the next command, although the docs say it never is.", "evidence": "'Took back #2: issue BOLT.' is followed by 'Recorded #2. BOLT in stock: 5 pcs.'; tests/test_ledger.py:69 misses it because it never saves and reloads."},
  {"file": "stockbook/reports.py", "line": 68, "problem": "`history --limit N` returns the oldest N movements instead of the N most recent ones that the docs and --help promise.", "evidence": "With movements on 2024-01-01 and 2024-01-02, `history --limit 1` prints only #1 of 2024-01-01; the code uses movements[:limit]."},
  {"file": "stockbook/importer.py", "line": 24, "problem": "`import` does not check for whole quantities, so fractional amounts of pcs/box items are accepted from delivery files, contrary to the README.", "evidence": "Importing 'BOLT,2.5,1' prints 'Received 1 lines.' and stock shows 2.5 pcs; the same kind of quantity typed at the command line is refused."},
  {"file": "tests/test_storage.py", "line": 47, "problem": "The failed-save test makes json.dumps fail before any file is opened, so it cannot detect a save that damages the book or leaves a .tmp file behind.", "evidence": "With save() changed to write directly over the book, a simulated disk-full error changed the book, yet all 43 tests passed (exit status 0); removing the tmp cleanup also passed."},
  {"file": "tests/test_reports.py", "line": 17, "problem": "The test named for an item 'down to its level' uses stock 10 against level 12, so it does not protect the documented 'at or below the reorder level' boundary.", "evidence": "After changing <= to < in low_items, an item with stock 10 and level 10 gives 'Nothing to order.' and all 43 tests still pass."},
  {"file": "stockbook/csvfiles.py", "line": 34, "problem": "The duplicate-column check also applies to unlisted columns, so a CSV with two blank header cells is refused although the docs say unlisted columns are ignored.", "evidence": "Importing a file with header 'sku,quantity,cost,,' fails with 'a column occurs twice'."}
]
```
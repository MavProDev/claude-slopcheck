The project mostly works, but four documented behaviours are broken. Two of them, stock counts and imports, silently put wrong stock in the book. All 43 bundled tests pass and catch none of this.

I ran the real CLI on throwaway books in the temp folder, which I have since emptied. I changed nothing in the project and fixed nothing.

**What works**
- The README walkthrough gives exactly the output shown.
- A failed import leaves the book byte-identical.
- A version 1 file is read and upgraded.
- `--file` wins over `STOCKBOOK_FILE`.
- Transfers, export and count sheets worked in the cases I tried.
- I ran 1,500 random sequences of receive, issue, adjust, transfer and undo (about 21,800 accepted, 15,700 refused). Stock never went below zero at any location on any day, and the first-in-first-out quantities always matched the balance.

**What is broken**
1. **Late-entered stock counts:** the count is compared with today's stock, not the stock on the day of the count.
2. **Imports:** fractional quantities are accepted for items counted in whole units.
3. **Movement numbers:** a number is given out again after `undo`.
4. **`history --limit N`:** it shows the oldest N movements, not the most recent.

There are also two minor edge cases, items 5 and 6 below.

**Why the tests miss them**
- The number-reuse test never saves and reloads the book, but every CLI command does.
- The count test has no movement after the count day.
- No test covers a successful `--limit` or a fractional `pcs` import.
- The "failed save" test makes `json.dumps` fail, which happens before the temporary file exists. The write-failure cleanup is therefore never tested.

**Likely fixes (not applied or tested)**
- **Count:** pass `until=day` to `balance`.
- **Import:** call `require_whole` in `_read_receipt`.
- **Numbers:** save `self.next_number`.
- **History:** use `movements[-limit:]`.

```json
[
  {"file": "stockbook/stocktake.py", "line": 37, "problem": "`count apply --date DAY` compares the count with the current balance instead of the balance at the end of DAY, so a count entered late records a wrong adjustment and corrupts the stock.", "evidence": "Receive 10 on 2024-01-01, issue 4 on 2024-02-10, then apply a count of 10 with --date 2024-01-31: it printed 'corrected 1. B at MAIN: +4'. Stock as of 2024-01-31 became 14 (counted 10) and current stock 10 (should be 6). The docstring says 'a count made at the end of `day`' and docs/csv.md tells users to pass --date when entering a count later."},
  {"file": "stockbook/importer.py", "line": 24, "problem": "CSV import never calls require_whole, so fractional quantities are accepted for items in pcs or box, although the README says whole quantities are enforced for files too.", "evidence": "Importing 'B,2.5,1' for a pcs item printed 'Received 1 lines.' and stock showed 2.5 pcs; `issue B 2.5` was then refused with 'B is counted in whole pcs', so the fraction cannot be issued."},
  {"file": "stockbook/ledger.py", "line": 126, "problem": "to_dict saves next_number as the highest remaining number + 1 instead of self.next_number, so a movement number is reused after undo, which docs/file-format.md says never happens.", "evidence": "CLI: receive (#1), receive (#2), undo ('Took back #2'), receive gave 'Recorded #2' again; after undoing everything the next receipt was #1. The unit test passes only because it never saves and reloads."},
  {"file": "stockbook/reports.py", "line": 68, "problem": "`history --limit N` returns the first (oldest) N movements via movements[:limit] instead of the N most recent ones as documented.", "evidence": "With receipts on 2024-01-01, 01-02 and 01-03, `history --limit 1` printed only #1 of 2024-01-01; docs/commands.md and --help both say 'only the N most recent'."},
  {"file": "stockbook/storage.py", "line": 47, "problem": "save only handles OSError, so text that cannot be encoded as UTF-8 causes a traceback and leaves stock.json.tmp behind instead of a one-line refusal (minor edge case; the book itself is intact).", "evidence": "`edit B --name $'caf\\xe9'` (a Latin-1 byte) ended in 'UnicodeEncodeError: surrogates not allowed' from storage.py line 43; stock.json.tmp remained and `items` still showed the old name."},
  {"file": "stockbook/csvfiles.py", "line": 34, "problem": "The duplicate-column check also covers unlisted and blank headers, so a CSV with two empty trailing columns is refused although the docs say unlisted columns are ignored (minor).", "evidence": "A file with header 'sku,quantity,cost,,' and row 'B,2,1,,' was refused with 'i.csv: a column occurs twice'."}
]
```
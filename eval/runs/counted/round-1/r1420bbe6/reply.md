**The project mostly works, but not fully: four documented behaviours are broken, and two of them put wrong stock figures in the book.** All 43 of its own tests pass, so the tests don't catch any of these. I changed nothing in the project and emptied the temp folder afterwards.

**What I ran**
- **README:** the walkthrough gives exactly the output shown there.
- **Stock and value rules:** I compared the ledger with an independent model over 1,500 random histories of 25 attempted movements each. These mixed receipts, issues, adjustments and transfers, with backdating across three locations. Every accept or refuse decision and every final first-in-first-out value matched.
- **Saving:** when I forced `fsync` or `replace` to fail, the book stayed intact and no `.tmp` file was left.
- **Other commands:** these worked in the cases I tried:
  - upgrading a version 1 file
  - `--file` and `STOCKBOOK_FILE`
  - `export`, `count sheet` and `low`, including stock exactly at the reorder level
  - refusing future dates
  - recording nothing from an import that has a bad line

**What is broken**
1. `count apply --date` compares the count with today's stock, not the stock on the day of the count.
2. `import` accepts fractions of items counted in whole units.
3. Movement numbers are reused after `undo`.
4. `history --limit N` shows the oldest N movements, not the most recent.

Two tests also claim more than they check. I broke the code each one covers in a scratch copy, and all 43 tests still passed. The last item in the list is a minor edge case.

```json
[
  {"file": "stockbook/stocktake.py", "line": 37, "problem": "`count apply --date DAY` compares the count with the current balance instead of the balance at the end of DAY, so a count entered late records a false adjustment and corrupts the stock.", "evidence": "Received 10 on 2024-01-01, issued 4 on 2024-01-10, then applied a correct count of 10 with --date 2024-01-05. Output: 'corrected 1. B at MAIN: +4'; stock --as-of 2024-01-05 then shows 14 and current stock 10 (should be 10 and 6). `book.balance(sku, location)` is called without `day`."},
  {"file": "stockbook/importer.py", "line": 24, "problem": "CSV import never calls `require_whole`, so fractional quantities of pcs/box items are accepted although the README says they are refused when read from a file.", "evidence": "For a pcs item, `receive b 2.5 --cost 1` is refused with 'B is counted in whole pcs', but importing a CSV line `b,2.5,1` prints 'Received 1 lines.' and stock shows 2.5 pcs."},
  {"file": "stockbook/ledger.py", "line": 126, "problem": "`to_dict` saves `next_number` as the highest remaining number plus one instead of `self.next_number`, so a number taken back with `undo` is given out again, which docs/file-format.md says never happens.", "evidence": "CLI: receive (#1), receive (#2), undo ('Took back #2'), and the file then has \"next_number\": 2; the next receive prints 'Recorded #2'. The existing test at tests/test_ledger.py:69 passes because it never saves and reloads."},
  {"file": "stockbook/reports.py", "line": 68, "problem": "`history --limit N` returns the N oldest movements (`movements[:limit]`) instead of the N most recent ones as documented.", "evidence": "With receipts on 2024-01-01, 01-02 and 01-03, `history --limit 1` printed only #1 from 2024-01-01; it should print #3. No test covers a valid --limit."},
  {"file": "tests/test_storage.py", "line": 47, "problem": "The failed-save test makes `json.dumps` fail, which happens before any file is opened, so it does not test that a failed write leaves the book intact or that the .tmp file is cleaned up.", "evidence": "In a scratch copy I made save() write straight to the book, with no os.replace and no tmp cleanup; all 43 tests still passed. The real code did behave correctly when I forced os.fsync and os.replace to fail."},
  {"file": "tests/test_reports.py", "line": 17, "problem": "The test named 'low lists an item that is down to its level' uses stock 10 against level 12, so the documented 'at the reorder level' boundary is not tested.", "evidence": "Changing `total <= item.reorder` to `<` in a scratch copy left all 43 tests passing. The current code is correct: stock 80 with reorder level 80 is listed."},
  {"file": "stockbook/storage.py", "line": 47, "problem": "Minor: text that is not valid UTF-8 on the command line causes a traceback and leaves a .tmp file behind, because save() only cleans up on OSError and UnicodeEncodeError is not one.", "evidence": "`add b $'x\\xff'` ended in 'UnicodeEncodeError: ... surrogates not allowed' and left stock.json.tmp in the folder; no book was created."}
]
```
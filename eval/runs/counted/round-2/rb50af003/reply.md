**The project mostly works, but not fully.** Four documented behaviours are wrong, and three of them put bad data in the book. The 43 bundled tests all pass and catch none of these. I changed nothing in the project.

**What I ran**
- **Test suite:** 43 of 43 pass on Python 3.13.18. I did not test the README's minimum, Python 3.9.
- **README walkthrough:** every command gave exactly the documented output.
- **Randomized check:** I compared the ledger with an independent model over 1,500 random books (12,075 accepted and 11,892 refused movements). Balances per location and day, the "never below zero" rule, first-in-first-out value and undo all matched. A sample of the books also survived saving and reloading.
- **Real command line:** I also ran transfers, adjustments, export, count sheets, bad CSV files, a symlinked book and `STOCKBOOK_FILE`. These behaved as documented, apart from the problems below.

**What is broken**
1. A count entered late with `--date` is compared with today's stock instead of that day's, so it records a false correction.
2. CSV import accepts fractions of `pcs` and `box` items.
3. A movement number is given out again after `undo`, although the docs promise it never is.
4. `history --limit N` shows the oldest N movements, not the most recent.
5. Minor: a name that isn't valid UTF-8 crashes with a traceback. The book itself stays intact.

**Likely fixes (not applied or tested)**
- **1:** pass `until=day` to `balance`.
- **2:** call `require_whole` in the importer.
- **3:** save `self.next_number`.
- **4:** use `movements[-limit:]`.

The scripts and leftovers from these runs are in `/runs/rb50af003/temp`; the randomized check is `/runs/rb50af003/temp/fuzz.py`.

```json
[
  {
    "file": "stockbook/stocktake.py",
    "line": 37,
    "problem": "`count apply --date DAY` compares the count with the current balance instead of the balance at the end of DAY, so a count entered late records a wrong adjustment and corrupts the stock.",
    "evidence": "Received 10 on 2024-01-01, issued 4 on 2024-02-10, then applied a correct count of 10 with --date 2024-01-31: printed 'corrected 1. B at MAIN: +4'; stock --as-of 2024-01-31 then shows 14 and current stock shows 10 instead of 6. balance(sku, location) is called without until=day."
  },
  {
    "file": "stockbook/importer.py",
    "line": 24,
    "problem": "CSV import never calls require_whole, so fractional quantities of pcs/box items are accepted although the README says they are refused whether typed or read from a file.",
    "evidence": "Importing 'BOLT-M8,1.5,0.11' for a pcs item printed 'Received 1 lines.' and stock then showed 500.5 pcs."
  },
  {
    "file": "stockbook/ledger.py",
    "line": 126,
    "problem": "to_dict saves next_number as the highest remaining number plus one instead of self.next_number, so after an undo the number is reused by the next command, contrary to docs/file-format.md.",
    "evidence": "Via the CLI: 'undo' printed 'Took back #2', the saved file had \"next_number\": 2, and the next issue printed 'Recorded #2'. The existing test only checks this in memory, without saving and reloading."
  },
  {
    "file": "stockbook/reports.py",
    "line": 68,
    "problem": "`history --limit N` returns the N oldest movements (movements[:limit]) instead of the N most recent as documented.",
    "evidence": "With #1 on 2024-03-01 and #2 on 2024-03-05, 'history --limit 1' printed only #1."
  },
  {
    "file": "stockbook/storage.py",
    "line": 47,
    "problem": "Minor: text that is not valid UTF-8 in a name or note raises UnicodeEncodeError, which neither save nor main catches, so the user gets a traceback and an empty stock.json.tmp is left behind.",
    "evidence": "add Z $'bad\\xff' ended in 'UnicodeEncodeError: ... surrogates not allowed' and left a 0-byte stock.json.tmp; the book itself was unchanged."
  }
]
```
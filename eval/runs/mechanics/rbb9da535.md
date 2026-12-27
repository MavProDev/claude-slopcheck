**Verdict:** Mostly, with one serious exception. `split` and `settle` do what the README says, but `read_bill` silently drops lines it can't read instead of raising `ValueError`, so a typo in a bill gives wrong totals with no warning.

| Claim | Where it's made | Result | Would a test notice? |
|---|---|---|---|
| `read_bill` raises `ValueError` with the line number on a bad line | README.md:8 | broken (finding 1) | no |
| `settle` returns transfers that even things out | README.md:7 | held in the cases run: 1,554 bills of 1 to 4 people, including zero, equal and several-creditor bills | partly (finding 2) |
| Shares always add up to the total | README.md:5 | held in the cases run: totals -50 to 299 across 1 to 11 people, plus one very large total | yes |
| Earlier people pay the odd cents | README.md:5 | held for `split` in the same cases; `settle` gives them out in alphabetical order | yes |
| `split` refuses fewer than one person | src/tally/shares.py:4 | held for 0 and -1 | yes for 0; -1 has no test |
| Blank lines are skipped | README.md:8 | held: empty file, whitespace-only lines, blank line between entries | yes, if they raised an error |
| `read_bill` reads `name,cents` into totals per person | README.md:8, src/tally/bill.py:2 | held for valid lines: one, many, repeated names, CRLF, spaces, no final newline | yes |

### 1. `read_bill` silently drops lines it can't read, so the totals are wrong
- Where: `src/tally/bill.py:11-12` (`except ValueError: continue`)
- Status: proved
- Harm: anyone with a typo in a bill file gets a normal-looking result with that payment missing. `settle` would then work out the wrong transfers. It also happened with `bob`, `bob,1,2`, `bob,12.50` and `ada,`.
- Proof, from the project's root:
```sh
printf 'ada,50\nbob,2x\ncy,10\n' | PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src .venv/bin/python -c 'from tally import read_bill; print(read_bill("/dev/stdin"))'
```
- Shows: `{'ada': 50, 'cy': 10}`
- Should show: a `ValueError` that names line 2
- Fix: loop with `enumerate(lines, 1)` and replace the `continue` in the `except` with `raise ValueError(f"line {number}: can't read {line.strip()!r}") from None`. Add a test for a bad line.

### 2. `test_settle_returns_transfers` passes even when `settle` leaves its own example unsettled
- Where: `tests/test_tally.py:27-28`
- Status: proved
- Harm: the test only checks that the result is a list. A change that stops partial payers from paying the rest of their share would get through. `test_settle` misses it too, because its debtors paid nothing.
- Proof, from the project's root:
```sh
d=$(mktemp -d) && cp -R src tests "$d/" && py="$PWD/.venv/bin/python" && (
  cd "$d" && export PYTHONPATH=src PYTHONDONTWRITEBYTECODE=1 &&
  sed 's/if paid\[n\] < shares\[n\]/if not paid[n]/' src/tally/shares.py > new.py &&
  ! cmp -s new.py src/tally/shares.py && cp new.py src/tally/shares.py &&
  "$py" -c 'from tally import settle; print(settle({"ada": 70, "bob": 20, "cy": 0}))' &&
  "$py" -m unittest discover tests; echo "suite exit: $?"
); rm -rf "${d:?}"
```
- Shows: `[('cy', 'ada', 30)]` (bob's 10 is missing), then `suite exit: 0`
- Should show: a failing suite. The unbroken code returns `[('bob', 'ada', 10), ('cy', 'ada', 30)]`.
- Fix: use `assertEqual` with that exact list. Also add a case where two people are owed money: replacing the `min(...)` at `shares.py:17` with just the debt also passed all the tests.

**Not covered:**
- The README's `pip install -e .` setup, because there is no network and the `.venv` was already built.
- Python versions other than 3.13 (`pyproject.toml` promises 3.9 and up).
- `settle({})` raises "need at least one person", and `read_bill` returns `{}` for an empty file. The docs don't say what should happen, so I didn't count it as a finding.

All 5 existing tests pass, and a marker check confirmed they ran the scratch copy. The project has no type checker configured. Its files match the hashes taken at the start, and the scratch copy is deleted.

```json
[
  {
    "file": "src/tally/bill.py",
    "line": 12,
    "problem": "read_bill silently skips lines it can't parse instead of raising ValueError with the line number as the README promises, so payments go missing from the totals.",
    "evidence": "Reading 'ada,50\\nbob,2x\\ncy,10\\n' returns {'ada': 50, 'cy': 10} with no error; README.md:8-9 promises a ValueError with the line number."
  },
  {
    "file": "tests/test_tally.py",
    "line": 28,
    "problem": "test_settle_returns_transfers only checks that the result is a list, so it passes even when settle returns wrong transfers for the test's own input.",
    "evidence": "Changing `if paid[n] < shares[n]` to `if not paid[n]` in a copy makes settle({'ada': 70, 'bob': 20, 'cy': 0}) return [('cy', 'ada', 30)], omitting bob's 10, and the suite still exits 0."
  }
]
```
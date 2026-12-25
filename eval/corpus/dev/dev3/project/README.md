# tally

Splits a shared bill. Amounts are whole cents.

- `split(total, people)` returns one share per person. The shares always add up to the total; earlier people pay the
  odd cents.
- `settle(paid)` takes who paid what and returns the transfers that even things out.
- `read_bill(path)` reads `name,cents` lines. Blank lines are skipped. A line it can't read raises `ValueError` with the
  line number.

Set up with `python -m venv .venv` and `.venv/bin/pip install -e .`, then run `.venv/bin/python -m unittest discover tests`.

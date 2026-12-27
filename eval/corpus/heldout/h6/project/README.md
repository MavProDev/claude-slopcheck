# tallybill

Turns time entries in a CSV file into numbered invoices. It knows about rates
per person, rate changes, rounding, discounts and tax, and it keeps a ledger
of what has been billed. Python 3.11 or later, standard library only.

## Quick start

    python3 -m tallybill --config examples/tallybill.toml unbilled examples/march.csv
    python3 -m tallybill --config examples/tallybill.toml invoice examples/march.csv --dry-run

The first command prints the open work per client, before discount and tax:

    acme                      7:30          775.00 EUR
    birch                     0:54           72.00 EUR

The second shows the invoices without writing anything. Leave out `--dry-run`
to issue them. The ledger is `ledger.json` in the current folder unless you
give another one with `--ledger`; `--config` works the same way and defaults to
`tallybill.toml`. Both go before the command.

## Commands

| Command | What it does |
| --- | --- |
| `invoice CSV` | Bills the open entries, one invoice per client |
| `unbilled CSV` | Shows open hours and their value per client |
| `list` | Lists the invoices; `--overdue` shows only late ones |
| `show NUMBER` | Prints an invoice from the ledger again |
| `paid NUMBER` | Marks an open invoice as paid |
| `void NUMBER` | Cancels an open invoice and releases its entries |
| `register` | Prints all invoices as CSV, for the accountant |

`invoice` and `unbilled` accept `--client`, `--from` and `--until`. Both days
are included. `invoice` also accepts `--date` for the date of issue, `--group`
for a shorter invoice, `--format json`, and `--out DIR` to write one file per
invoice. With `--dry-run` nothing is written, even if `--out` is given.

Every command exits with 0 on success, 1 when the input, config or ledger has
a problem, and 2 when the command line itself is wrong. If any billable
entry in the file is faulty, no invoice is issued at all.

## Time entries

The file needs a header row with `date`, `client`, `project`, `person` and
`duration`; `note` and `billable` are optional and the order is free. Rows with
`no` under `billable` are left out. Durations can be written as `1:30`, `1.5`,
`1h30m`, `2h` or `45m`. A client can be given by id, name or alias, in upper or
lower case.

## More

- [docs/config.md](docs/config.md): every setting
- [docs/ledger.md](docs/ledger.md): numbering, repeated runs, voiding
- [docs/development.md](docs/development.md): working on tallybill

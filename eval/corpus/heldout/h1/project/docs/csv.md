# CSV files

Files are UTF-8, with or without the mark that spreadsheets put in front, and
use commas. The first line names the columns. Their order doesn't matter, and
columns that aren't listed here are ignored. Empty lines are skipped.

If a line can't be read, the message gives its number. If anything in a file is
refused, nothing from that file is recorded.

## Deliveries

`import delivery.csv` receives every line.

| Column | |
|---|---|
| `sku` | an item that exists |
| `quantity` | more than zero |
| `cost` | for one unit |
| `location` | optional, `MAIN` when empty or missing |
| `date` | optional, `YYYY-MM-DD`; when empty or missing, the day given with `--date`, or today |
| `note` | optional |

```
sku,quantity,cost,note
BOLT-M8,1000,0.11,delivery 77
WIRE-2,250.5,0.4,delivery 77
```

## Count sheets

`count sheet --location SHELF > sheet.csv` prints one line for every item. The
quantity in the book isn't on the sheet, so that nobody copies it. Fill in the
`counted` column and run `count apply sheet.csv`.

- A line with nothing in `counted` is left alone. Write `0` for an empty shelf.
- The same item can't be counted twice at one location.
- Where the count is different, an adjustment is recorded with the note
  "stock count".
- Give the day of the count with `--date` when you enter it later.

`sku`, `location` and `counted` are needed; the other columns are for the reader.

## Export

`export` prints every movement by day, with the columns `number`, `date`,
`kind`, `sku`, `name`, `quantity`, `unit`, `location`, `to_location`, `cost` and
`note`. The quantity of an issue is positive; that of an adjustment has a sign
when it is negative.

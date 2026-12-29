# Commands

`python3 -m stockbook [--file BOOK] COMMAND ...`

Every command has `--help`. The exit status is 0 when it worked, 1 when the
request was refused, with the reason on standard error, and 2 when the command
line itself is wrong. A command that is refused leaves the book as it was.

## Items

| Command | |
|---|---|
| `add SKU NAME [--unit UNIT] [--reorder N]` | Add an item. The unit is `pcs` unless given, and can't be changed later. |
| `edit SKU [--name NAME] [--reorder N]` | Change the name or the reorder level. `--reorder none` removes the level. |
| `items` | List all items. |

## Movements

| Command | |
|---|---|
| `receive SKU QUANTITY --cost COST` | Goods come in. The cost is for one unit, with up to four decimals. |
| `issue SKU QUANTITY` | Goods go out. |
| `adjust SKU QUANTITY` | Correct the stock, up or down: `adjust BOLT-M8 -3`. |
| `transfer SKU QUANTITY SOURCE TARGET` | Move goods between two locations. |
| `undo` | Take back the movement that was entered last, whatever its day. |

All but `undo` take `--date YYYY-MM-DD` and `--note TEXT`. `receive`, `issue` and
`adjust` also take `--location`, which is `MAIN` unless given. A location exists
as soon as something is moved there.

`undo` can be repeated to go further back. A delivery or a count that was read
from a file is one movement per line, so it takes one `undo` for each.

## Reports

| Command | |
|---|---|
| `stock [--location L] [--as-of DAY]` | Stock per item and location. Places with none are left out. |
| `low` | Items whose stock, in all locations together, is at or below the reorder level. Items without a level are never listed. |
| `history [SKU] [--since DAY] [--limit N]` | Movements by day, oldest first. With `--limit`, only the N most recent ones. |
| `value [--as-of DAY]` | What the stock is worth, per item and in total. |

`--as-of` includes the day itself, and so does `--since`.

## Files

| Command | |
|---|---|
| `import CSV [--date DAY]` | Receive a delivery. |
| `export` | Print all movements as CSV. |
| `count sheet [--location L]` | Print a sheet for counting one location. |
| `count apply CSV [--date DAY]` | Correct the book from a filled-in sheet. |

See [csv.md](csv.md) for the columns.

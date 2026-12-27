# The saved file

The book is a JSON object in UTF-8.

| Key | |
|---|---|
| `version` | 2 |
| `next_number` | the number for the next movement |
| `items` | a list, by SKU |
| `movements` | a list, in the order they were entered |

An item has `sku`, `name`, `unit` and `reorder`, which is `null` without a level.

A movement has these keys:

| Key | |
|---|---|
| `number` | Counts up from 1. A number is never given out twice, even if its movement was taken back with `undo`, so it is safe to write it on a delivery note. |
| `day` | `YYYY-MM-DD` |
| `kind` | `receive`, `issue`, `adjust` or `transfer` |
| `sku` | the item |
| `quantity` | positive, except for an adjustment down |
| `location` | where it happened; for a transfer, where the goods left |
| `to_location` | where a transfer went, otherwise `null` |
| `cost` | of one unit, for a receipt, otherwise `null` |
| `note` | text, may be empty |

Quantities and costs are strings, so that no program rounds them.

## Saving

A change is written to `stock.json.tmp` next to the book, which then takes the
place of the book in one step. If writing fails, the book is as it was. Before
that, the book is copied to `stock.json.bak`. To go back one change, copy that
file over the book.

## Older files

Version 1 had no locations, transfers or reorder levels. Such a file is read as
if everything had happened at `MAIN`, and is saved as version 2 by the next
command that changes it. A file from a later version is refused.

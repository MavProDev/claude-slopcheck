# The ledger

The ledger is a JSON file with every invoice as it was issued, the state of the
numbering, and a fingerprint of each entry that has been billed. Keep it
under backup. It is not made for two people who run tallybill at the same moment.

## Numbers

Invoice numbers look like `INV-2026-001`. The year is that of the date of
issue. Counting starts at 001 for each year, and no number is ever given out
twice. After 999 the numbers simply get longer.

A dry run shows the numbers that the real run would use, and does not use
them up.

## Running again

You can export the same period as often as you like. An entry that is already
on an invoice is not billed again, even if colleagues have added forgotten
entries to the export since. Two rows that are the same in every column count as two
entries, and both are billed.

An entry whose date, client, project, person, duration or note was changed after
billing counts as a new one. Void the invoice first if you need to correct it.

## Voiding

`void` cancels an open invoice. It stays in the ledger and in the register with
the status `void`, and its number is not freed. Its entries are open again, so
the next run bills them under a new number. A paid invoice can't be voided.

## Printing again

`show` prints an invoice from the ledger with the lines, amounts and dates it
was issued with, also after the rates in the config have changed. Names,
addresses, the currency and the footer come from the current config.

# slotbook

Books meeting rooms. Times are minutes after midnight, so 9:30 is 570.

## Rules

- A booking lasts from 15 minutes to 2 hours. Longer or shorter ones are refused.
- Two bookings may not overlap. Back-to-back bookings are fine: one can start in the minute another ends.
- The day runs from 480 (8:00) to 1080 (18:00).

## Package slots

- `Book` returns `ErrOverlap`, `ErrLength` or `ErrDay` when a rule is broken, and `ErrName` for an empty name or one with
  a line break.
- `Cancel` returns `ErrNotFound` if there is no booking with that name.
- `List` returns a copy in order of start time. Changing it doesn't change the calendar.
- `Free` returns every gap in the day, including the one after the last booking.
- `Save` and `Load` keep the calendar in a text file, one booking per line.

## Command

    slotbook <file> book <name> <start> <end>
    slotbook <file> cancel <name>
    slotbook <file> list

Exits with status 1 if something was refused.

## Tests

Run `go test ./...`.

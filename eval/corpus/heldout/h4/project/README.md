# repcal

Repeating calendar events, as a small JavaScript library and a command line.
Every second Tuesday, the last day of the month, 29 February, and the dates
that turned out differently. No dependencies; it needs Node 22 or later.

## Command line

```console
$ repcal add "Team meeting" --start 2025-01-07 --repeat "every second tuesday" --at 09:30 --minutes 45
e1: Team meeting, every 2 weeks on Tuesday
$ repcal add "Pay rent" --start 2025-01-01 --repeat "every month on the last day"
e2: Pay rent, every month on the last day
$ repcal dates e1 --from 2025-01-01 --limit 4
2025-01-07 Tue
2025-01-21 Tue
2025-02-04 Tue
2025-02-18 Tue
```

Real life gets in the way of a rule, so single dates can be left out, moved or
added:

```console
$ repcal skip e1 2025-02-04
e1: skipped 2025-02-04
$ repcal move e1 2025-01-21 2025-01-23
e1: moved 2025-01-21 to 2025-01-23
$ repcal extra e1 2025-01-31
e1: added 2025-01-31
$ repcal agenda --from 2025-01-20 --to 2025-02-18
2025-01-23 Thu  09:30    Team meeting (e1)
2025-01-31 Fri  all day  Pay rent (e2)
2025-01-31 Fri  09:30    Team meeting (e1)
2025-02-18 Tue  09:30    Team meeting (e1)
```

`repcal try "<rule>"` shows what a rule does without saving anything:

```console
$ repcal try "every year on 29 february" --start 2025-01-01 --limit 3
every year on the 29th of February
2028-02-29 Tue
2032-02-29 Sun
2036-02-29 Fri
```

If `repcal` is not on your `PATH`, run `node bin/repcal.js` instead of
`repcal`. `repcal help` lists every command and option.

The calendar is one JSON file: `--file`, else `$REPCAL_FILE`, else
`calendar.json` in the current directory. It is created by the first `add`.
There is no locking, so let only one command change a calendar at a time.

The exit code is 0 when a command worked, 2 when the command line was wrong
(an unknown option, a missing argument) and 1 for everything else (no such
event, a rule or date that cannot be read, a broken file). Messages about problems go
to standard error.

## Library

```js
const { createEvent, skipDate, occurrencesBetween } = require('repcal');

const meeting = createEvent({
  title: 'Team meeting',
  start: '2025-01-07',
  repeat: 'every second tuesday',
});
const changed = skipDate(meeting, '2025-01-21');

console.log(occurrencesBetween(changed, '2025-01-01', '2025-02-28').map((o) => o.date));
// [ '2025-01-07', '2025-02-04', '2025-02-18' ]
```

Events are plain objects and are never changed in place: `skipDate`,
`moveDate`, `addDate` and `restoreDate` return a new event. An occurrence has a
`date`; a moved one also has `movedFrom`, and an extra one has `extra: true`.
Bad input throws a `RepcalError`.

| Function | Result |
| --- | --- |
| `parseRule(text)` | the rule as an object |
| `normalizeRule(rule, start)` | the rule, checked and with its gaps filled from the start date |
| `describeRule(rule)` | the text of a normalized rule |
| `ruleDates(rule, start)` | an iterator over the dates of a rule, without exceptions |
| `createEvent(fields)` | an event from `title`, `start`, `repeat` and optionally `at`, `minutes` |
| `occurrencesBetween(event, from, to)` | occurrences in a period, both ends included |
| `nextOccurrences(event, from, limit)` | the first occurrences on or after a date |
| `agenda(events, from, to)` | occurrences of several events in order, each with its `event` |
| `toICalendar(events, now)` | iCalendar text |
| `loadCalendar(file)`, `saveCalendar(file, calendar)` | read and write a calendar file |

## More

- [docs/rules.md](docs/rules.md): how rules are written and what they mean
- [docs/exceptions.md](docs/exceptions.md): skipping, moving and adding dates
- [docs/files.md](docs/files.md): the calendar file and the iCalendar export

## Tests

`npm test`. The suite also runs every console example in this file and in
`docs/` and compares the output.

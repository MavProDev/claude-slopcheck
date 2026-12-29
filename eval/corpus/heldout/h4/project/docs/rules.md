# Rules

A rule is a line of text: `every`, how often, on which days, and optionally an
end. Capitals don't matter.

## How often

| Text | Meaning |
| --- | --- |
| `every day`, `every 3 days` | counted from the start date |
| `every weekday` | Monday to Friday |
| `every tuesday`, `every mon, wed and fri` | those days, every week |
| `every second tuesday`, `every other tuesday` | those days, every 2 weeks |
| `every 2 weeks on tue and thu` | the same, in the long form |
| `every month on the 15th`, `every month on the 1st and 15th` | days of the month |
| `every month on the last day` | the 28th, 29th, 30th or 31st |
| `every 3 months on the first monday` | a weekday of the month |
| `every month on the first and third monday` | more than one of them |
| `every year on 29 february`, `every year on february 29` | one date of the year |
| `every year on the 4th thursday of november` | a weekday of one month |

Weekdays and months can be shortened to three letters. `first` to `fifth` can
be written as words, and any position as a number: `2nd`. The interval can be 1
to 999.

If the days are left out, the start date decides:

```console
$ repcal try "every 2 weeks" --start 2025-03-06 --limit 2
every 2 weeks on Thursday
2025-03-06 Thu
2025-03-20 Thu
$ repcal try "every month" --start 2025-03-06 --limit 2
every month on the 6th
2025-03-06 Thu
2025-04-06 Sun
$ repcal try "every year" --start 2025-03-06 --limit 2
every year on the 6th of March
2025-03-06 Thu
2026-03-06 Fri
```

## The start date

A rule picks no date before the start date. The start date itself is only included if
the rule picks it.

Intervals count from the day, week, month or year that the start date is in,
and weeks begin on Monday. This matters when the start date is not one of the
days of the rule. 2025-01-01 is a Wednesday, so the Tuesday of its week is
already over, and a two-week rule goes on with the week after next:

```console
$ repcal try "every second tuesday" --start 2025-01-01 --limit 2
every 2 weeks on Tuesday
2025-01-14 Tue
2025-01-28 Tue
```

## Days that don't exist

A month without the day is passed over. Nothing is moved to a nearby date:

```console
$ repcal try "every month on the 31st" --start 2025-01-01 --limit 3
every month on the 31st
2025-01-31 Fri
2025-03-31 Mon
2025-05-31 Sat
$ repcal try "every month on the fifth friday" --start 2025-01-01 --limit 3
every month on the 5th Friday
2025-01-31 Fri
2025-05-30 Fri
2025-08-29 Fri
```

Use `last day` or `last friday` for a date in every month. When two parts of a
rule pick the same date, it counts once:

```console
$ repcal try "every month on the 30th and last day" --start 2025-03-01 --limit 4
every month on the 30th and last day
2025-03-30 Sun
2025-03-31 Mon
2025-04-30 Wed
2025-05-30 Fri
```

A day that its month never has is refused:

```console
$ repcal try "every year on 30 february" --start 2025-01-01
repcal: February never has 30 days
```

## The end

`until 2025-06-30` includes that day. `for 10 times`, or just `10 times`, stops
after that many dates of the rule, up to 9999. Skipped and moved dates count,
extra dates don't. A rule has one end at most.

```console
$ repcal try "every friday until 2025-01-17" --start 2025-01-01
every week on Friday until 2025-01-17
2025-01-03 Fri
2025-01-10 Fri
2025-01-17 Fri
$ repcal try "every friday for 2 times" --start 2025-01-01
every week on Friday for 2 times
2025-01-03 Fri
2025-01-10 Fri
```

A rule without an end goes on to the end of 2199. Dates from 1900-01-01 to
2199-12-31 are accepted.

## Rule objects

`createEvent` takes an object in `repeat` as well as text. `parseRule` returns
one:

| Field | Values |
| --- | --- |
| `freq` | `'day'`, `'week'`, `'month'` or `'year'` |
| `interval` | 1 to 999, 1 if left out |
| `weekdays` | weekly: list of 1 (Monday) to 7 (Sunday) |
| `days` | monthly and yearly: list of 1 to 31, or -1 for the last day |
| `ordinals`, `weekday` | monthly and yearly, instead of `days`: list of 1 to 5, or -1 for the last, and one weekday |
| `month` | yearly: 1 to 12 |
| `count` or `until` | the end |

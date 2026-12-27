# Files

## The calendar file

```json
{
  "version": 1,
  "nextId": 2,
  "events": [
    {
      "id": "e1",
      "uid": "0b0e7c0e-5f0c-4a55-9d55-0d3f3c1f2a10",
      "title": "Team meeting",
      "start": "2025-01-07",
      "repeat": "every 2 weeks on Tuesday",
      "at": "09:30",
      "minutes": 45,
      "skip": ["2025-02-04"],
      "moves": [{ "from": "2025-01-21", "to": "2025-01-23" }],
      "extra": ["2025-01-31"]
    }
  ]
}
```

- `repeat` is a rule as in [rules.md](rules.md). repcal writes it in one
  standard form with the days filled in, so `every month` from 6 March is saved
  as `every month on the 6th`.
- `at` is missing for an all-day event. `minutes`, from 1 to 1440, is optional
  and needs `at`. Times have no time zone.
- `skip`, `moves` and `extra` can be left out when you write the file by hand.
- `nextId` is the number of the next event. Ids of removed events are not used
  again.
- `uid` identifies the event in other calendar programs. It never changes.

The whole file is checked each time it is read. If anything in it is wrong, the
command stops with a message and leaves the file alone. Fields repcal doesn't
know are dropped the next time it writes the file. A new version is written
to a temporary file in the same directory and then renamed, so an interrupted
command leaves the old calendar in place. If the calendar is a symbolic link,
the file it points to is replaced and the link stays.

## iCalendar

`repcal export` writes iCalendar (RFC 5545) to standard output, for all events or
for the ids you name:

```console
$ repcal add "Team meeting" --start 2025-01-01 --repeat "every second tuesday" --at 09:30 --minutes 45
e1: Team meeting, every 2 weeks on Tuesday
$ repcal skip e1 2025-01-28
e1: skipped 2025-01-28
$ repcal export e1 | tr -d '\r' | grep -v -e UID -e DTSTAMP
BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//repcal//repcal//EN
BEGIN:VEVENT
DTSTART:20250114T093000
RRULE:FREQ=WEEKLY;INTERVAL=2;BYDAY=TU
EXDATE:20250128T093000
DURATION:PT45M
SUMMARY:Team meeting
END:VEVENT
END:VCALENDAR
```

- `DTSTART` is the first date of the rule, which can be later than the start
  date of the event.
- Skipped dates become `EXDATE`, extra dates `RDATE`. Each moved date is a
  `VEVENT` of its own with the same `UID` and a `RECURRENCE-ID`.
- An event without `minutes` is exported without a duration.
- Times are local ("floating"): 09:30 is 09:30 wherever the calendar is opened.
- An empty calendar can't be exported.

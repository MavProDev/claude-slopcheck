Yes, repcal works. The core (rules, exceptions, export) held up under every check I ran. The problems I found are all edge cases, and none gives a wrong date for valid input.

**What I ran**
- **Test suite:** `node --test` gives 48 passes and 0 failures. It also runs every console example in the README and `docs/`.
- **Rule dates:** I generated 3,987 random events covering all four frequencies, intervals, "last", ordinals and both kinds of end. A separate day-by-day Python implementation of the documented rules gave the same first dates (up to 60 per event), with 0 mismatches.
- **iCalendar export:** I read the same 3,987 exports back with python-dateutil, including random skips, moves and extra dates. The results matched `occurrencesBetween` from 1985 to 2060, with 0 mismatches. I did not import the files into a real calendar program.
- **Consistency:** for each random event, the described rule read back to the same rule, `nextOccurrences` agreed with `occurrencesBetween`, and no date appeared twice.
- **Command line:** I tried bad dates, null fields, symbolic links, limits and the 2199 boundary by hand. The failures are listed below.

I changed nothing in the project. My scripts are in `/runs/r1e6b741b/temp`: `gen.js`, `cmp.py` and `brute.py`.

**Findings**

The first is the one most worth fixing: a hand-edited calendar file can crash every command that loads it. The last three are minor.

```json
[
  {
    "file": "src/store.js",
    "line": 20,
    "problem": "A calendar file with \"skip\", \"moves\" or \"extra\" set to null passes the list check (`record[name] ?? []`) but then crashes createEvent with an uncaught TypeError, instead of the clean error message docs/files.md promises for a bad file.",
    "evidence": "With \"skip\": null in the event, `repcal list` prints a stack trace, `TypeError: skip is not iterable at createEvent (src/event.js:83)`. \"moves\": null gives `Cannot read properties of null (reading 'map')`, and \"extra\": null gives `extra is not iterable`."
  },
  {
    "file": "src/store.js",
    "line": 72,
    "problem": "If the calendar is a symbolic link whose target does not exist yet, saving replaces the link with a regular file, although docs/files.md says the link stays and the file it points to is written.",
    "evidence": "link.json -> d/real.json (missing), then `REPCAL_FILE=link.json repcal add A ...` exits 0; afterwards link.json is a regular file and d/ is empty. existsSync follows the link and returns false, so the rename overwrites the link itself."
  },
  {
    "file": "src/occurrences.js",
    "line": 41,
    "problem": "agenda only checks its dates inside the per-event loop, so with an empty calendar invalid or reversed dates are accepted and reported as success.",
    "evidence": "With no events, `repcal agenda --from 2025-02-30 --to garbage` and `repcal agenda --from 2025-05-01 --to 2025-01-01` both print `nothing planned` with exit 0; with one event in the calendar both fail with exit 1."
  },
  {
    "file": "src/cli.js",
    "line": 78,
    "problem": "The default 7-day agenda fails when it starts in the last six days of the supported range, because the computed end date goes past 2199-12-31 and is not capped.",
    "evidence": "With one event, `repcal agenda --from 2199-12-28` prints `repcal: 2200-01-03 is outside the years 1900 to 2199`, exit 1, although the date given is valid."
  },
  {
    "file": "src/cli.js",
    "line": 114,
    "problem": "`try` prints the rule description to standard output before it validates --limit, so a usage error leaves partial output.",
    "evidence": "`repcal try \"every day\" --limit 0` prints `every day`, then `--limit must be a whole number above 0`, exit 2."
  },
  {
    "file": "src/store.js",
    "line": 69,
    "problem": "The public saveCalendar does not check event ids, so saving an event made with the public createEvent writes a file that loadCalendar then rejects; the helper that assigns ids (insertEvent) is not exported and the README does not mention the need for an id.",
    "evidence": "`saveCalendar(f, {nextId: 2, events: [createEvent({...})]})` succeeds, then `loadCalendar(f)` throws `an event has no valid id`."
  },
  {
    "file": "src/ics.js",
    "line": 61,
    "problem": "The UID is exported without the text escaping used for SUMMARY, so a custom uid containing a comma, semicolon or backslash produces an invalid iCalendar TEXT value; generated UUIDs are not affected.",
    "evidence": "createEvent({uid: 'a,b;c', ...}) exports as `UID:a,b;c` rather than `UID:a\\,b\\;c`."
  }
]
```
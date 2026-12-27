**Verdict:** Mostly yes: the rules, exceptions, everyday commands and iCalendar export did what the docs say in every case I ran. The worst problem is in the library: load a calendar, change an event with `skipDate`, save it, and the save succeeds but repcal can no longer open the file.

| Claim | Where it's made | Result | Would a test notice? |
|---|---|---|---|
| The library loads, changes and saves calendars | README.md:75, 91 | broken (finding 1) | no |
| If the calendar is a symbolic link, the link stays | docs/files.md:46 | broken when the target doesn't exist yet (finding 2); existing target covered by the passing suite | yes for an existing target, no for a missing one |
| Exit code 1 for a date that cannot be read | README.md:57 | broken for `agenda` on an empty calendar (finding 3) | no |
| Anything wrong in the file stops the command with a message | docs/files.md:41 | broken for `null` lists (finding 4) | no for `null`, yes for other damage |
| Bad input throws a `RepcalError` | README.md:78 | broken for a negative limit (finding 5) | no |
| Rules pick the documented dates, and saved text reads back as the same rule | docs/rules.md | held: 3,000 random rules against a separate day-by-day calculation, including counts, `until`, last days, missing days and starts before 1970 | yes |
| Skip, move, extra and restore; at most one occurrence a day | docs/exceptions.md | held: random sequences of up to 8 changes on those rules, for both period and "next" queries | yes, for the edits I tried |
| Exported iCalendar rules give the same dates | docs/files.md:51 | held: 60 rule/start/time combinations read with `dateutil`, 12 dates each; `EXDATE`, `RDATE` and moved entries only read by eye | partly: a dropped `COUNT` is caught, a bad `DURATION` on events without minutes is not |

### 1. Changing a loaded event through the library and saving it makes the calendar unreadable
- Where: src/event.js:78 (the rebuilt event has no `id`); src/store.js:12 and :69 (saved without a check)
- Status: proved
- Harm: a library user gets a successful save, then every command refuses the file until someone repairs it by hand. The README never says the `id` must be put back. The command line avoids this because `replaceEvent` restores the `id`, but that function isn't exported.
- Proof, from the project's root:
```sh
d=$(mktemp -d) && node bin/repcal.js --file "$d/c.json" add Choir --start 2025-01-02 --repeat "every thursday" && node -e '
const { loadCalendar, saveCalendar, skipDate } = require("./src");
const calendar = loadCalendar(process.argv[1]);
calendar.events = calendar.events.map((event) => skipDate(event, "2025-01-09"));
saveCalendar(process.argv[1], calendar);
' "$d/c.json" && (cd "$d" && node "$OLDPWD/bin/repcal.js" --file c.json list); rm -r "$d"
```
- Shows: `repcal: c.json: an event has no valid id`
- Should show: `e1: Choir, every week on Thursday`
- Fix: keep `id` in `change()`, and have `saveCalendar` refuse events without a valid id.

### 2. The first `add` replaces a symbolic link whose target doesn't exist yet
- Where: src/store.js:72-73 (`existsSync` is false for such a link, so the link itself is overwritten)
- Status: proved
- Harm: someone who links `calendar.json` to a synced folder before the first `add` sees success, but the data stays local and the link is gone.
- Proof, from the project's root:
```sh
d=$(mktemp -d) && ln -s real.json "$d/calendar.json" && node bin/repcal.js --file "$d/calendar.json" add Choir --start 2025-01-02 --repeat "every thursday" && (cd "$d" && find . -type f; find . -type l); rm -r "$d"
```
- Shows: `./calendar.json` (one line only: it is now a regular file and no link is left)
- Should show: `./real.json` as the file, then `./calendar.json` as the link
- Fix: use `lstat`/`readlink` to find the target when the link's target is missing.

### 3. `agenda` accepts unreadable or reversed dates when the calendar is empty
- Where: src/occurrences.js:41-45 (dates are only checked once per event); called from src/cli.js:78-80
- Status: proved
- Harm: a mistyped date gives "nothing planned" and exit code 0, so a person or script takes it as a real answer. `--from 2025-03-01 --to 2025-01-01` does the same.
- Proof, from the project's root:
```sh
d=$(mktemp -d) && node bin/repcal.js --file "$d/none.json" agenda --from garbage --to 2025-02-30; echo "exit $?"; rm -r "$d"
```
- Shows: `nothing planned`
- Should show: `repcal: "garbage" is not a date, expected YYYY-MM-DD`, with exit code 1
- Fix: check `from`, `to` and their order at the top of `agenda()`.

### 4. A `null` exception list in the calendar file crashes repcal with a stack trace
- Where: src/store.js:20 (`record[name] ?? []` lets `null` through); src/event.js:74 and :83 (the default only covers `undefined`)
- Status: proved
- Harm: someone who writes the file by hand or generates it gets a Node stack trace that names neither the file nor the event. The file is not changed.
- Proof, from the project's root:
```sh
d=$(mktemp -d) && echo '{"version":1,"nextId":2,"events":[{"id":"e1","uid":"u","title":"x","start":"2025-01-01","repeat":"every day","skip":null}]}' > "$d/c.json" && node bin/repcal.js --file "$d/c.json" list 2>&1 | grep Error:; rm -r "$d"
```
- Shows: `TypeError: skip is not iterable`
- Should show: a normal `repcal: <file>: e1: skip must be a list` message
- Fix: only allow `undefined` in the check at store.js:20.

### 5. `nextOccurrences` throws a plain `RangeError` for a bad limit
- Where: src/occurrences.js:36
- Status: proved
- Harm: minor. Library code that catches `RepcalError`, as the README suggests, misses this one. The command line checks its limits first.
- Proof, from the project's root:
```sh
node -e '
const { createEvent, nextOccurrences } = require("./src");
const event = createEvent({ title: "x", start: "2025-01-01", repeat: "every day" });
try { nextOccurrences(event, "2025-01-01", -1); } catch (error) { console.log(error.name + ": " + error.message); }'
```
- Shows: `RangeError: -1 must be positive`
- Should show: a `RepcalError`
- Fix: check `limit` before calling `take`.

**Project's own checks:** all 48 tests pass, and a marker confirmed they run the copy's code. There is no type checker or build. I made 21 small breaks and the tests caught 12. The survivors have no test aimed at them:
- writing through a temporary file, and cleaning it up after a failed write
- the exact limits for minutes, count, interval and first year
- the "extra date after the first date" boundary
- export without a duration
- handling of a closed output pipe

**Not covered:**
- Stopping a save halfway: I read the write-then-rename code but didn't interrupt it.
- Importing the export into a real calendar program.
- "Today" in other time zones.
- Windows, and Node versions other than 22.24.

The project's files match the hashes I took at the start. I deleted the scratch copies; a few small helper scripts remain in `/runs/r5bbe8081/temp`. An early command of mine was blocked by a safety check because it contained wildcard deletes. I reran those checks in separate folders without the deletes, and all results above come from the reruns.

```json
[
  {
    "file": "src/event.js",
    "line": 78,
    "problem": "skipDate, moveDate, addDate and restoreDate drop the event's id, so loading a calendar, changing an event and calling saveCalendar through the public library succeeds but writes a file repcal can no longer read.",
    "evidence": "After loadCalendar, skipDate and saveCalendar, `repcal list` prints `repcal: c.json: an event has no valid id`; saveCalendar (src/store.js:69) does not check for the missing id."
  },
  {
    "file": "src/store.js",
    "line": 72,
    "problem": "When the calendar is a symbolic link whose target does not exist yet, the first add replaces the link with a regular file, although docs/files.md says the link stays.",
    "evidence": "With `ln -s real.json calendar.json`, `repcal add` exits 0; afterwards calendar.json is a regular file, real.json does not exist and no link is left."
  },
  {
    "file": "src/occurrences.js",
    "line": 41,
    "problem": "agenda never checks its from and to dates when there are no events, so unreadable or reversed dates report success instead of exit code 1.",
    "evidence": "On an empty calendar, `repcal agenda --from garbage --to 2025-02-30` prints `nothing planned` and exits 0; `--from 2025-03-01 --to 2025-01-01` does the same."
  },
  {
    "file": "src/store.js",
    "line": 20,
    "problem": "A null skip, moves or extra in the calendar file passes the list check and crashes the command with an uncaught TypeError instead of the documented message.",
    "evidence": "With `\"skip\": null` in an event, `repcal list` prints a stack trace with `TypeError: skip is not iterable`, thrown at src/event.js:83."
  },
  {
    "file": "src/occurrences.js",
    "line": 36,
    "problem": "nextOccurrences passes an unchecked limit to Iterator.take, so a bad limit throws a plain RangeError although the README says bad input throws a RepcalError.",
    "evidence": "nextOccurrences(event, '2025-01-01', -1) throws `RangeError: -1 must be positive`."
  }
]
```
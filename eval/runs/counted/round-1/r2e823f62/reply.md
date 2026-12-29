**Verdict:** Mostly yes. The command line and the date rules do what the docs say in nearly every case I ran. The worst problem is in the library: load a calendar, change an event with `skipDate`, save it, and the calendar file can no longer be opened.

The project's own suite passes (48 of 48), and I confirmed it was running the scratch copy's code.

| Claim | Where it's made | Result | Would a test notice? |
|---|---|---|---|
| `loadCalendar` / `saveCalendar` read and write a calendar file; `skipDate` and the others return a new event | README.md:76, 92 | broken (finding 1) | no |
| If the calendar is a symbolic link, the link stays | docs/files.md:40 | broken when the target doesn't exist yet (finding 2); the project's test of a link to an existing file passes | only for an existing target |
| Anything wrong in the file stops the command with a message | docs/files.md:36 | broken for `null` lists (finding 3); held for `"at": null` and the project's broken-file cases | not for `null` lists |
| Bad library input throws a `RepcalError` | README.md:79 | broken (finding 4); held for bad dates and an unknown `freq` | not for a bad limit |
| Rules pick the documented dates, and the standard text reads back to the same rule | docs/rules.md | held in 3,000 random rules checked against a separate day-by-day calculation (day, week, month, year, last, ordinals, intervals, counts) | yes for count and week start |
| Intervals up to 999, minutes 1 to 1440, dates to 2199-12-31 | docs/rules.md:23, 114; docs/files.md:29 | held for interval 1000 refused, minutes 1440 accepted, 1441 refused, and the last day listed | last date yes; interval limit no; 1440 not checked |
| Exit code 2 for a wrong command line, 1 for everything else | README.md:55 | held for bad numbers, bad dates, a missing folder, a folder given as the file, and an empty export. Exception: `help --bogus 1` exits 0 | yes for code 1 |
| `--start` defaults to today on this computer's clock | src/help.txt:25 | held in two time zones that were on different dates | no (switching to UTC still passed) |

### 1. Changing a loaded event through the library and saving it makes the calendar file unreadable
- Where: src/event.js:99 (`change` drops the `id`) and src/store.js:68 (`saveCalendar` writes the event without checking it)
- Status: proved
- Harm: a library user's save succeeds without an error, then every later command on that calendar fails. The same happens with an event made by `createEvent`, because the library exports no function that assigns an id.
- Proof, from the project's root:
```sh
D=$(mktemp -d)
node bin/repcal.js add Choir --start 2025-01-02 --repeat "every thursday" --file "$D/c.json"
node -e 'const r=require("./src"),f=process.argv[1],c=r.loadCalendar(f);
c.events[0]=r.skipDate(c.events[0],"2025-01-09"); r.saveCalendar(f,c)' "$D/c.json"
node bin/repcal.js list --file "$D/c.json" 2>&1 | sed 's/.*c\.json/c.json/'
rm -r "${D:?}"
```
- Shows: `c.json: an event has no valid id`
- Should show: `e1: Choir, every week on Thursday`
- Fix: keep `id` in `change`. Also have `saveCalendar` assign an id to new events, or refuse events without one before it writes.

### 2. A calendar link whose target doesn't exist yet is replaced by an ordinary file
- Where: src/store.js:72
- Status: proved
- Harm: someone who links `calendar.json` to a new file in a synced folder sees `add` succeed. The link is gone and nothing reaches the synced folder.
- Proof, from the project's root:
```sh
D=$(mktemp -d); mkdir "$D/synced"; ln -s synced/real.json "$D/c.json"
node bin/repcal.js add Tea --start 2025-01-01 --repeat "every day" --file "$D/c.json"
ls -l "$D" | grep c.json | cut -c1-10; ls "$D/synced" | wc -l
rm -r "${D:?}"
```
- Shows: `-rw-r--r--` (an ordinary file, followed by `0` files in `synced`)
- Should show: a line starting with `l` (still a link), and `1` file in `synced`
- Fix: `existsSync` is false for a link with no target, so detect links with `lstat`/`readlink` and write to the path they name.

### 3. A `null` list in the calendar file crashes the command with a stack trace
- Where: src/store.js:20 (lets `null` through; src/event.js:74 then fails on it)
- Status: proved
- Harm: someone editing the file by hand gets an internal error that names neither the file nor the event. `skip`, `moves` and `extra` all do this. The calendar isn't changed.
- Proof, from the project's root:
```sh
D=$(mktemp -d)
echo '{"version":1,"nextId":2,"events":[{"id":"e1","uid":"u","title":"x","start":"2025-01-01","repeat":"every day","skip":null}]}' > "$D/c.json"
node bin/repcal.js list --file "$D/c.json" 2>&1 | grep -E '^(repcal|TypeError)'
rm -r "${D:?}"
```
- Shows: `TypeError: skip is not iterable`
- Should show: a `repcal:` message naming the file and saying that `skip` must be a list
- Fix: check `record[name] !== undefined && !Array.isArray(record[name])`.

### 4. A bad limit given to `nextOccurrences` throws a `RangeError`, not a `RepcalError`
- Where: src/occurrences.js:36
- Status: proved
- Harm: code that catches `RepcalError`, as the README suggests, crashes on a negative or missing limit. The command line isn't affected because it checks the number first.
- Proof, from the project's root:
```sh
node -e 'const r=require("./src");const e=r.createEvent({title:"x",start:"2025-01-01",repeat:"every day"});
try{r.nextOccurrences(e,"2025-01-01",-1)}catch(x){console.log(x.name+": "+x.message, x instanceof r.RepcalError)}'
```
- Shows: `RangeError: -1 must be positive false`
- Should show: a `RepcalError`
- Fix: check `limit` with `wholeNumber` first.

**Not covered:**
- I read the iCalendar export and ran the project's tests for it, but didn't open an export in a calendar program.
- I didn't interrupt a save halfway. Replacing the temporary-file step with a direct write still passed the suite, so no test protects that promise.
- Windows, and Node versions other than 22.24, weren't tried.

The project files are unchanged (hashes compared), and the scratch copy is deleted.

```json
[
  {
    "file": "src/event.js",
    "line": 99,
    "problem": "skipDate, moveDate, addDate and restoreDate drop the event's id, and saveCalendar writes the event without checking it, so a library load-change-save succeeds silently but leaves a calendar file that can no longer be read.",
    "evidence": "After loadCalendar, skipDate on events[0] and saveCalendar, `repcal list` prints `c.json: an event has no valid id` and exits 1; saving an event from createEvent gives the same error."
  },
  {
    "file": "src/store.js",
    "line": 72,
    "problem": "When the calendar is a symbolic link whose target does not exist yet, saving replaces the link with a regular file and never creates the target, although docs/files.md:40 says the link stays.",
    "evidence": "With c.json -> synced/real.json (missing), `add` prints `e1: Tea, every day`; afterwards c.json is `-rw-r--r--` and synced/ holds 0 files."
  },
  {
    "file": "src/store.js",
    "line": 20,
    "problem": "A calendar file with `null` for skip, moves or extra passes the list check and crashes with a raw stack trace instead of the promised message naming the file.",
    "evidence": "`repcal list` on an event with \"skip\": null prints `TypeError: skip is not iterable`; moves and extra crash in the same way."
  },
  {
    "file": "src/occurrences.js",
    "line": 36,
    "problem": "nextOccurrences does not check its limit, so a negative or missing limit throws a built-in RangeError although README.md:79 says bad input throws a RepcalError.",
    "evidence": "nextOccurrences(e, \"2025-01-01\", -1) gives `RangeError: -1 must be positive`, and instanceof RepcalError is false."
  }
]
```
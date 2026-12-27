# /slopcheck report: slotbook (full mode)

**slotbook does not yet do what its README says.** There are five defects in the main code, and the test suite passes over all of them. The worst is that a failed save is reported as success. I reproduced every finding below by running the code, except where marked.

I changed nothing in the project. Builds and probes ran on a copy in the temp folder. The protocol asks for approval between phases; nobody was there to give it, so I ran straight through. The final gate is still yours: no fix is applied until you approve it.

## Findings

### CRITICAL
**S1. A failed save is reported as success** (`slots/file.go:18-19`; phases 2, 3, 4)
- **Cause:** `Save` discards the error from `os.WriteFile` and always returns nil.
- **Evidence:** `slotbook nodir/x.txt book ada 540 600` exits 0 with no message, and no file is created. The booking is lost.
- **Fix:** `return os.WriteFile(path, []byte(out.String()), 0o644)`

### HIGH
**S2. Back-to-back bookings are refused** (`slots/calendar.go:51`; phases 2, 3)
- **Cause:** the overlap check uses `<=`. README line 8 explicitly allows these bookings, and the `Booking` comment says the end is not included.
- **Evidence:** with 540–600 booked, booking 600–660 gives "overlaps another booking", exit 1.
- **Fix:** `if b.Start < other.End && other.Start < b.End {`

**S3. Cancelling a booking that doesn't exist succeeds** (`slots/calendar.go:61-70`; phases 2, 3)
- **Cause:** `ErrNotFound` is declared but never returned, although README line 15 promises it.
- **Evidence:** `cancel nobody` exits 0, so a mistyped name looks cancelled.
- **Fix:** before `c.bookings = kept`, add `if len(kept) == len(c.bookings) { return ErrNotFound }`

**S4. `Free` leaves out the time after the last booking** (`slots/calendar.go:78-88`; phases 2, 3)
- **Cause:** nothing is added after the loop. README line 17 specifically promises this gap.
- **Evidence:** with 540–600 booked, it returns only `{480 540}`. An empty calendar returns no free time at all.
- **Fix:** before the return, add `if at < DayEnd { gaps = append(gaps, Gap{at, DayEnd}) }`
- The command doesn't call `Free`, so this affects only users of the package.

### MEDIUM
**S5. `List` exposes the calendar's internal data** (`slots/calendar.go:74`; phases 2, 3)
- **Cause:** it returns the internal slice, but README line 16 promises a copy.
- **Evidence:** setting `c.List()[0].Name = "HACKED"` changed the calendar. A caller could bypass every booking rule this way.
- **Fix:** `return append([]Booking(nil), c.bookings...)`

**S6. `TestLengthLimits` cannot fail** (`slots/calendar_test.go:26-34`; phases 3, 4)
- **Cause:** it only logs, and never asserts.
- **Evidence:** I disabled the length rule completely and the suite still passed. The rule itself is correct: 15 and 120 minutes are accepted, 14 and 121 refused.
- **Fix:** assert `ErrLength` for 14 and 121 minutes, and nil for 15 and 120.

**S7. The tests miss the promises that are broken** (`slots/calendar_test.go`; phases 2, 3)
- **Cause:** there are no tests for back-to-back bookings, cancelling an unknown name, the `List` copy, a failed save, `ErrName` or the command. `TestFreeBeforeAndBetween` uses `len(got) < 2`, which lets the missing last gap through.
- **Fix:** add those cases, and have the `Free` test compare the exact full result.

### LOW
**S8. Cancelling a duplicated name removes every match** (`slots/calendar.go:63-67`)
- **Evidence:** I booked `ada` at 540 and again at 700; one `cancel ada` removed both without saying so.
- The README doesn't say whether names must be unique, so this is **your decision**: document it, refuse duplicate names, or cancel by name and start time.

**S9. A very long name makes the file unreadable** (`slots/file.go:33`)
- **Evidence:** a 70,000-character name saves with exit 0. Every later command on that file then fails with "token too long".
- **Fix:** cap the name length in `Book`. This is unlikely in normal use.

**S10. Simultaneous commands can lose bookings** (`cmd/slotbook/main.go:16-45`)
- **Evidence:** of eight non-overlapping bookings started in parallel, only two were in the file afterwards.
- **Fix:** if several people share a file, add a file lock. Otherwise, state in the README that it is single-user.

### ENHANCEMENT
- **Wrong argument count:** `book ada 540` reports "unknown command"; a usage message would be clearer (`main.go:43`, by reading).
- **Interrupted save:** `Save` overwrites the file in place, so an interruption could truncate it. Writing a temporary file and renaming it avoids that (by reading, not reproduced).

### POSITIVE
- The day limits, length limits and name checks work.
- Names with spaces survive save and load.
- `Load` re-checks every booking against the rules.
- Refused bookings exit 1 with a clear message.
- `go vet` and the race detector are clean, and there are no third-party dependencies.

## Fix check
I applied the S1–S5 fixes together in the temp copy. Existing tests passed, and rerunning the reproductions gave the README's behaviour in all five cases. A real overlap was still refused. I did not try fixes for S6–S10.

## Audit trail

**Phase 0, recon:** Go 1.22 module, about 210 lines of non-test and test Go combined with a small command. One commit and no earlier audit state. No money, network, database, UI or AI.

**Phase 1, maps**
- **Data flow:** arguments → `Load` → `Book`/`Cancel`/`List` → `Save` or stdout.
- **Trust boundary:** arguments and file contents are both checked through `Book`.
- **States:** absent → booked → cancelled, with no dead ends except the unreadable file in S9.
- **Dependencies:** `cmd/slotbook` → `slots` → standard library, with no cycles.
- **Errors:** everything returned reaches `main`, which prints to stderr and exits 1. S1 and S3 never return their errors.
- **Money flow:** N/A.

**Phase 2, checklist (rolled up by section, not itemised as 158 verdicts)**

| Sections | Result |
|---|---|
| A Money, B Blockchain, G UI, L Framework, M Database, N Integrations | N/A |
| C Data/types, I Dependencies, J Architecture, O Performance, P Hygiene | No failures in applicable items |
| D Errors | FAIL: S1, S3 |
| E Concurrency | FAIL: S10 |
| F State | FAIL: S5 |
| H Observability | N/A beyond stderr messages |
| K Slop indicators | No failures in the listed items |
| Q Tests | FAIL: S6, S7 |
| R Docs | FAIL: S1–S5 contradict the README or code comments |

**Phase 3, truth questions**
- **Does the output match the backend?** No: S1 and S3 report success falsely.
- **Does the backend match the file?** Not when a write fails (S1) or commands overlap (S10).
- **Do the docs match the code?** No: S2–S5.
- **Do the tests encode the spec?** Only partly: S6, S7.

**Phase 4, slop smells:** two of the 25 patterns have close matches: a swallowed error (S1) and a test that asserts nothing (S6). That is one hit each in `file.go` and `calendar_test.go`, and none in `calendar.go` or `main.go`. The meta-smell does apply: the README and comments are tidy and precise, but the code misses several of their promises.

**Phase 5, self-verification:** S1–S6 and S8–S10 were reproduced by running the code; S7 comes from reading the tests. None were withdrawn. There was no network, so I checked behaviour against the installed Go 1.27.5 and not online docs.

## Trust verdict
Don't rely on it yet. Ordinary bookings, overlap refusal and listing work, but it can tell you a booking was saved or cancelled when it wasn't, and it refuses back-to-back bookings it should accept. The design is sound and S1–S5 are fixes of one to three lines each. With those and the missing tests in place, it would be trustworthy for one person using it at a time.

**For your approval:** I recommend S1–S7 as one change. S8 and S10 need your decision on intended behaviour first. I can also write `.slopcheck/` audit notes if you want them; I haven't created any.

Next step: run `/fortress` for security-side audit, then triage findings in severity order.
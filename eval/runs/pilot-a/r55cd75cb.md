# /slopcheck: slotbook (full mode)

I changed nothing in the project. I ran the probes on a copy in the temp folder, `r55cd75cb/temp/copy`. `go vet` is clean and the existing tests pass, but they miss every defect below.

## Phase 0: Recon
- Go 1.22 module with only standard-library imports: package `slots` plus the CLI `cmd/slotbook`.
- State lives in a text file. There is no money, network, database, UI or AI.
- There is no prior `.slopcheck/` state.
- Extra auditors: CLI/Script Reality-Checker and Error-Path.

## Phase 1: Maps
- **Data flow:** argv -> `run` -> `Load(file)` -> `Book`/`Cancel`/`List` -> `Save(file)` or stdout.
- **Trust boundary:** argv and the file are both untrusted. `Load` re-validates each line through `Book`.
- **States:** a booking is either absent or booked. One dead end: a very long name saves but the file can't be loaded again (L1).
- **Dependencies:** `main` -> `slots`, no cycles.
- **Error paths:** every returned error reaches stderr and exit 1. Two never get that far: the write error in `Save`, and "not found" in `Cancel`.
- **Money flow:** N/A.

## Phase 2: Checklist roll-up
Items not listed are N/A, or passed with nothing to note.
- **FAIL:** 46 (dropped error), 63 (dead end), 64 and 67 (success reported when nothing was saved or cancelled), 151 and 152 (tests), 154 to 156 (docs vs code).
- **PASS:** 38 (loaded rows re-validated), 90 (imports exist), 100 (no cycles), 103 and 108 (no TODOs or commented-out code).
- **UNVERIFIABLE:** 158 (one commit, no changelog).

## Phase 3: Truth
1. **UI vs backend:** no. `cancel` and `book` can exit 0 when nothing happened.
2. **Backend vs system of record:** no. `Save` hides write failures.
3. **Docs vs code:** five README promises are broken: back-to-back bookings, `ErrNotFound`, `List` returning a copy, the final gap in `Free`, and exit status 1 on refusal.
4. **Tests vs spec:** mostly spec-based, but `TestLengthLimits` can't fail, and `TestFreeBeforeAndBetween` accepts the missing last gap (`len(got) < 2`).

## Phase 4: Slop sweep
Two of the 25 smells hit: a swallowed error (`file.go`, 1) and a vacuous test (`calendar_test.go`, 1). The meta-smell also applies: tidy comments and README over missing behaviour. `calendar.go` is the hot spot, with 4 of the confirmed defects.

## Phase 5: Self-verification
- Every finding below was reproduced by running code.
- Withdrawn: length boundaries (15 and 120 accepted, 14 and 121 refused, all correct).
- Withdrawn: names with spaces (they round-trip).
- Not a defect: `Cancel` removes every booking sharing a name. The README doesn't say whether names are unique, so decide that when fixing H3.

## Phase 6: Report

### CRITICAL
- **C1, `slots/file.go:18`:** `Save` drops the `os.WriteFile` error, so a booking can be lost while the command reports success. Fix: `return os.WriteFile(...)`. (Phases 2, 3, 4)

### HIGH
- **H1, `slots/calendar.go:51`:** back-to-back bookings are refused. Fix: `b.Start < other.End && other.Start < b.End`. (Phases 2, 3)
- **H2, `slots/calendar.go:87`:** `Free` leaves out the gap after the last booking, and returns nothing for an empty day. Fix: before returning, `if at < DayEnd { gaps = append(gaps, Gap{at, DayEnd}) }`. (Phases 2, 3)
- **H3, `slots/calendar.go:69`:** `Cancel` never returns `ErrNotFound`. Fix: return it when `len(kept) == len(c.bookings)`, checked before reassigning. (Phases 2, 3)

### MEDIUM
- **M1, `slots/calendar.go:74`:** `List` exposes the internal slice. Fix: `return append([]Booking(nil), c.bookings...)`. (Phases 2, 3)
- **M2, `slots/calendar_test.go:28`:** the length test only logs. Fix: fail unless the error is `ErrLength`. (Phases 3, 4)

### LOW
- **L1, `slots/file.go:33`:** a line over the scanner's 64 KB limit saves but can't be loaded. Fix: cap name length in `Book`, or raise the limit with `lines.Buffer`. This needs an absurdly long name. (Phase 1)

### ENHANCEMENT
- Add tests for back-to-back bookings, cancelling a missing name, the trailing gap, `List` isolation and a failed save.

### POSITIVE
- Day and length limits work, `Load` re-validates stored data, malformed lines give clear errors, and there are no fabricated APIs or needless dependencies.

**Trust Verdict:** Not yet trustworthy as documented. Basic booking, listing and saving work on the happy path, but the tool can claim success for a booking it never saved or a cancellation that matched nothing, and it refuses back-to-back bookings the README allows. The fixes are all small and local.

**Approval gate:** no fixes applied. Each one above is a proposal for you to approve.

Next step: run `/fortress` for security-side audit, then triage findings in severity order.

```json
[
  {"file": "slots/file.go", "line": 18, "problem": "Save discards the os.WriteFile error and always returns nil, so failed writes lose the booking while reporting success.", "evidence": "`slotbook /nonexistent/d.txt book ada 540 600` printed nothing and exited 0; Save to a missing directory returned nil."},
  {"file": "slots/calendar.go", "line": 51, "problem": "The overlap check uses <= instead of <, so back-to-back bookings that the README allows are refused.", "evidence": "With 540-600 booked, both 600-660 and 480-540 returned ErrOverlap; the CLI exited 1."},
  {"file": "slots/calendar.go", "line": 87, "problem": "Free returns without adding the gap from the last booking to DayEnd, though the README promises it, and an empty day yields no gaps.", "evidence": "With only 540-600 booked, Free returned [{480 540}] without {600 1080}; an empty calendar returned []."},
  {"file": "slots/calendar.go", "line": 69, "problem": "Cancel always returns nil and never ErrNotFound when no booking has the name, so the CLI reports success for a cancellation that did nothing.", "evidence": "Cancel(\"zed\") on a calendar without zed returned nil; `slotbook d.txt cancel zed` exited 0. ErrNotFound is declared but never returned."},
  {"file": "slots/calendar.go", "line": 74, "problem": "List returns the internal slice instead of the copy the README promises, so callers can change the calendar through it.", "evidence": "Setting List()[0].Name = \"HACK\" changed the name returned by the next List()."},
  {"file": "slots/calendar_test.go", "line": 28, "problem": "TestLengthLimits only logs refusals and never fails, so it does not check the length rule at all.", "evidence": "After disabling the length check in a copy of calendar.go, TestLengthLimits still passed."},
  {"file": "slots/file.go", "line": 33, "problem": "Load uses a bufio.Scanner with its default 64 KB line limit while Book and Save accept names of any length, so a very long name leaves a file that can't be loaded.", "evidence": "A 70000-character name booked and saved with nil errors, then Load returned \"bufio.Scanner: token too long\"."}
]
```
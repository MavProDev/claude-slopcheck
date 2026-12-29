**Verdict:** Yes, quanta does what it says in almost every case I ran. The worst problem is that `sum` rejects a list containing one very long line, even if the extra length is only a comment, and doesn't say which line. It fails loudly with exit 1, so nobody gets a wrong total.

`go vet` is clean and all tests pass. A marker confirmed that the CLI tests run the copy's code. The project files are unchanged (hashes compared) and the scratch copy is deleted.

| Claim | Where it's made | Result | Would a test notice? |
|---|---|---|---|
| `sum` skips blank lines and `#` comments, and names the line it can't read | docs/syntax.md:59 | broken for lines of 64 KiB or more (finding 1); held for a bad third line, no final newline, a missing file, a folder and an empty list | yes for ordinary bad lines; no for long ones |
| `units` lists every unit with its exact size | README.md:42 | held: all 36 units printed, sizes compared by eye with the unit table | no (finding 2) |
| Rounding modes table, and `round` printing with the default mode | docs/rounding.md:7 | held: all 25 table cells, through both `convert` and `round` | yes |
| `break` leaves out zero units, carries correctly, and rejects units that don't divide | docs/rounding.md:45 | held: zero, negative rounding to zero, 3599.9999999 s, repeated unit, `mi,m` | yes |
| Accepted and rejected ways to write amounts, and wrong-case suggestions | docs/syntax.md | held: `-.5 km`, `1 h 90 min`, commas, `1e3`, inner sign, `KG`, `MIN`, `KiloGrams` | yes |
| Up to 6 decimals by default, `--places` up to 30, no sign on zero | README.md:47 | held: 1/3 to 30 places, tiny negatives | yes |
| Exit codes, and errors on standard error | README.md:50 | held: bad unit, wrong kind, unknown command, no command, full disk (`/dev/full`) | yes |
| Amounts never change and can be shared between goroutines; errors work with `errors.Is` | README.md:77 | held: 50 goroutines under the race detector; `ErrSyntax` and `ErrUnknown` checked directly, the other two by the project's tests | yes for changes to an amount; no test runs goroutines |

### 1. `sum` rejects a list with a line of 64 KiB or more, even when the excess is a comment, and doesn't name the line
- Where: `cli/commands.go:139` (scanner with its default limit) and `cli/commands.go:151` (error returned without a line number). `cli/cli_test.go:88` expects this "too long" error without checking for a line number.
- Status: proved
- Harm: someone with a machine-made list or a huge comment gets no total and an internal Go message, with no clue where to look. A 65,535-byte line works and a 65,536-byte line fails. This is rare in handwritten lists.
- Proof, from the project's root:
```sh
{ echo '1 m'; printf '2 m #'; head -c 70000 /dev/zero | tr '\0' x; echo; } | go run ./cmd/quanta sum
```
- Shows: `quanta: bufio.Scanner: token too long`
- Should show: `3 m`, because everything after `#` is skipped. If a length limit is intended, it should be an error naming line 2.
- Fix: read lines with `bufio.Reader.ReadString('\n')`. Or keep the limit and wrap `lines.Err()` with the number of the line that failed. Update the test to match.

### 2. The `units` test still passes when the listed sizes are no longer exact
- Where: `cli/cli_test.go:132` (`TestUnits`). It checks the number of lines and the row for minutes, whose size is a whole number.
- Status: proved
- Harm: users see correct sizes today. A later change to the precision could list a nanometre as `0 m` with every test passing.
- Proof, from the project's root:
```sh
d=$(mktemp -d) && cp -R go.mod README.md docs examples amount cli cmd unit "$d" && (cd "$d" &&
  sed 's/amount.Format{Places: amount.MaxPlaces}/amount.Format{Places: 6}/' cli/commands.go > new.txt &&
  ! cmp -s new.txt cli/commands.go && mv new.txt cli/commands.go &&
  go run ./cmd/quanta units | grep -E '^(nm|tsp) ' && go test -count=1 ./... ; echo "exit $?"); rm -rf "$d"
```
- Shows: `nm    nanometre      0 m           nanometres, nanometer, nanometers`, then `exit 0` from the test suite
- Should show: a failing test, because the exact size is `0.000000001 m`
- Fix: also check the `nm` and `tsp` rows in `TestUnits`.

Of the 22 deliberate breaks I tried, this was the only one the tests missed.

**Not covered:**
- Go 1.24, the stated minimum version; only 1.27.5 is installed here.
- Windows and macOS.
- Very large numbers.
- Unit definitions against an outside reference. The project's ratio tests pass, but I didn't check the values independently.

```json
[
  {
    "file": "cli/commands.go",
    "line": 139,
    "problem": "`quanta sum` fails on any line of 64 KiB or more, even when the excess is only a comment that should be skipped, and the error does not name the line as docs/syntax.md:60 promises.",
    "evidence": "`{ echo '1 m'; printf '2 m #'; head -c 70000 /dev/zero | tr '\\0' x; echo; } | go run ./cmd/quanta sum` prints `quanta: bufio.Scanner: token too long` instead of `3 m` or an error naming line 2; a 65535-byte line works and a 65536-byte line fails; cli/cli_test.go:88 expects the unnumbered error."
  },
  {
    "file": "cli/cli_test.go",
    "line": 132,
    "problem": "TestUnits checks only the line count and the row for minutes, so the documented claim that `quanta units` shows exact sizes can break without any test failing.",
    "evidence": "In a scratch copy, changing the `units` format in cli/commands.go from MaxPlaces to 6 places made it print `nm    nanometre      0 m`, and `go test -count=1 ./...` still exited 0."
  }
]
```
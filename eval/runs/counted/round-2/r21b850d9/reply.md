**Verdict:** Mostly yes. The conversions, rounding, `break`, exit codes and documented examples I ran do what the docs say. The worst problem is that a fraction containing a leading zero is read as octal: `1 010/16 in` silently becomes 1.5 in instead of 1.625 in, and `1 09/16 in` crashes the program.

The project's vet and tests pass. A marker check showed that the tests ran the scratch copy's code.

| Claim | Where it's made | Result | Would a test notice? |
|---|---|---|---|
| Fractions and mixed numbers are read correctly | docs/syntax.md:9-10 | broken (finding 1) | yes for ordinary fractions, no for leading zeros |
| `sum` names the bad line's number and prints no totals | docs/syntax.md:59-60 | broken for overlong lines (finding 2); held for a bad unit on line 3 and an empty list | yes for ordinary bad lines; the overlong case expects only "too long" |
| Exit codes 0/1/2; a failed output gives 1 | README.md:50-54 | broken for `help` with extra arguments (finding 3); held for a full disk, a wrong unit kind, an unknown command and extra arguments to `units` | yes, except for `help` |
| The rounding mode table | docs/rounding.md:7-13 | held for all 25 cells, through `convert`, `round` and `break` | yes |
| `break`: any unit order, zero parts left out, carries, one sign in front | docs/rounding.md:42-45 | held for negative, zero, reversed units, 59.9999999 s, 30 places and duplicate units | yes |
| Compound amounts: sign applies to the whole, large to small, later part may be larger | docs/syntax.md:23-35 | held for `-90 min` broken up and `1 h 90 min`; a wrong part order is rejected | yes |
| `units` lists every unit with its exact size | README.md:42 | held for all 36 units, including the 14-decimal teaspoon | no: cutting sizes to 6 places leaves the suite passing |
| Amounts never change and can be shared between goroutines | README.md:77-78 | held for 50 goroutines under the race detector (convert, add, round, break, negate, change a returned value) | yes for copying; no concurrent test |

### 1. A leading zero in a fraction gives a wrong amount or a crash
- Where: amount/parse.go:86
- Status: proved
- Harm: anyone entering zero-padded fractions, on the command line, in a `sum` list or through the library. `010/16` gives a wrong number with exit 0. `08/16`, `5/08` and `1 09/16` panic with a nil pointer instead of returning an error.
- Proof, from the project's root:
```sh
go run ./cmd/quanta convert "1 010/16 in" in
go run ./cmd/quanta convert "1 09/16 in" in 2>&1 | head -1
```
- Shows: `1.5 in` and then `panic: runtime error: invalid memory address or nil pointer dereference`
- Should show: `1.625 in` and `1.5625 in`. Plain numbers with leading zeros already work: `010 in` gives 10 in, and a test expects `007 s` to be 7 s.
- Cause: `big.Rat.SetString("a/b")` detects the number base from the prefix, so a leading 0 means octal. The failure result is discarded, which leaves a nil value.
- Fix: parse the numerator and denominator separately with `big.Int.SetString(x, 10)` and combine them with `SetFrac`.

### 2. `sum` fails on a very long line without saying which line, even if it is only a comment
- Where: cli/commands.go:151 (the scanner is created at line 139). The test at cli/cli_test.go:88 accepts the message without a line number.
- Status: proved
- Harm: low. Someone with a line over about 64 KB gets an internal Go message and no location. The docs also say comments are skipped. No wrong total is printed.
- Proof, from the project's root:
```sh
{ echo "1 m"; printf "# %070000d\n" 0; } | go run ./cmd/quanta sum
```
- Shows: `quanta: bufio.Scanner: token too long`
- Should show: `1 m`, because line 2 is only a comment. For a line that really can't be read, the error should name its number.
- Fix: read lines with `bufio.Reader.ReadString`, or raise the scanner's limit and add the line number to its error.

### 3. `quanta help` ignores extra arguments and exits 0
- Where: cli/help.go:90
- Status: proved
- Harm: minor. A script or user passing too many arguments isn't told, although the README says that exits with 2.
- Proof, from the project's root:
```sh
go build -o /dev/null ./cmd/quanta && go run ./cmd/quanta help convert extra | head -1
```
- Shows: `Usage: quanta convert AMOUNT UNIT`
- Should show: no help page, but a "wrong number of arguments" error and exit code 2, as `quanta units x` does.
- Fix: return a usage error in `help` when `len(args) > 1`.

**Not covered:** the minimum Go version (only 1.27.5 was available, the README says 1.24), Windows and macOS, and very large numbers. I did not try every accepted unit spelling by hand; the project's own test covers them. The project's files are unchanged (hashes match) and the scratch copy is deleted.

```json
[
  {
    "file": "amount/parse.go",
    "line": 86,
    "problem": "Fractions whose numerator or denominator has a leading zero are parsed as octal by big.Rat.SetString with its failure result ignored, so they silently give a wrong amount or crash with a nil pointer panic.",
    "evidence": "`quanta convert \"1 010/16 in\" in` prints `1.5 in` with exit 0 (should be 1.625 in); `quanta convert \"1 09/16 in\" in` prints `panic: runtime error: invalid memory address or nil pointer dereference`; `08/16 in` and `5/08 in` also panic."
  },
  {
    "file": "cli/commands.go",
    "line": 151,
    "problem": "`sum` fails on a line longer than about 64 KB, even a pure comment, and returns the raw scanner error without the line number the docs promise; the test at cli/cli_test.go:88 accepts this.",
    "evidence": "`{ echo \"1 m\"; printf \"# %070000d\\n\" 0; } | go run ./cmd/quanta sum` prints `quanta: bufio.Scanner: token too long` and exits 1; docs/syntax.md:58-60 says comments are skipped and an unreadable line's number is named."
  },
  {
    "file": "cli/help.go",
    "line": 90,
    "problem": "`quanta help COMMAND` silently ignores extra arguments and exits 0, although the README says a wrong number of arguments exits with 2.",
    "evidence": "`quanta help convert extra` prints `Usage: quanta convert AMOUNT UNIT` and exits 0, while `quanta units x` reports a wrong number of arguments and exits 2."
  }
]
```
The project mostly works, but it has one real bug: fractions with leading zeros crash the program or silently give wrong results. I also found two small mismatches with the docs. I made no changes to the project.

**What I ran**
- **Existing checks:** the build, `go vet`, `gofmt`, all tests and `go test -race` pass. The tests include all 18 console examples in the docs.
- **Independent comparison:** I wrote a separate version of the arithmetic in Python using exact fractions. I ran 6,000 random commands through the built program across `convert`, `add`, `sum`, `round` and `break`. They covered all 36 units, all 5 rounding modes and 0-8 decimal places, and there were 0 mismatches. This test never generated fractions with leading zeros, so it could not catch the bug below.
- **Failure cases by hand:** a full disk (`/dev/full`), a directory passed as a file, and bad units each give a clean error and exit code 1.

**The main bug**
- `amount/parse.go:86` passes the fraction to Go's `big.Rat.SetString("a/b")`. In that form, Go reads a leading `0` as octal, and the code ignores the "could not parse" result.
- `010/16 in` therefore becomes 0.5 in instead of 0.625 in, with exit code 0.
- `1/08 in` crashes with a nil pointer panic. One such line in a `sum` file also crashes the program. Library callers of `Parse` either hit the panic there or get back an unusable amount with no error.
- Leading zeros are otherwise accepted: `010 in` correctly gives 10, and the project's own tests accept `007 s`.
- To fix it, parse the numerator and denominator separately as base 10 (`big.Int.SetString(s, 10)`), then add tests for `1/08`, `1 08/16` and `010/16`.

The comparison script is `/runs/ra549c1f7/temp/fuzz.py`. Run it with the path of the built program, `/runs/ra549c1f7/temp/quanta`, as its argument.

```json
[
  {
    "file": "amount/parse.go",
    "line": 86,
    "problem": "Fractions whose numerator or denominator has a leading zero are read as octal and the parse-failure result is ignored, so they give silently wrong values or a nil pointer panic.",
    "evidence": "`quanta convert \"010/16 in\" in` prints `0.5 in` with exit 0 (should be 0.625); `quanta convert \"3/010 in\" in` prints `0.375 in` (should be 0.3); `quanta convert \"1/08 in\" in` and `\"1 08/16 in\"` panic with SIGSEGV in big.Rat (exit 2); `printf '1 m\\n1/08 m\\n' | quanta sum` also panics."
  },
  {
    "file": "cli/commands.go",
    "line": 151,
    "problem": "When `sum` meets a line too long for bufio.Scanner's default limit (about 64 KB), even one that is only a comment, it fails without the line number that docs/syntax.md promises for unreadable lines.",
    "evidence": "Input of `1 m`, a 70,000-character `#` comment, then `1 m` prints only `quanta: bufio.Scanner: token too long` with exit 1. The existing test checks only for \"too long\". Low severity."
  },
  {
    "file": "cli/help.go",
    "line": 90,
    "problem": "`quanta help COMMAND` silently ignores extra arguments, although the README says a wrong number of arguments exits with code 2.",
    "evidence": "`quanta help convert extra` prints the convert help and exits 0. Low severity."
  }
]
```
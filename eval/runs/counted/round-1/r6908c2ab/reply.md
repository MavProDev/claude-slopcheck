The project works, with one real bug: fractions with a leading zero give silently wrong answers or crash the program. Everything else I tried behaved as documented.

**The bug (`amount/parse.go:86`)**
- `number` passes the fraction text to `big.Rat.SetString("a/b")`. In that form Go treats a leading `0` as an octal prefix.
- **Wrong answer, exit 0:** `quanta convert "010/3 in" in` prints `2.666667 in`; the correct result is 3.333333. `1/010 in` prints `0.125 in` instead of 0.1.
- **Crash:** `09/10 in`, `1 08/16 in` and `1/08 in` panic with a nil pointer dereference. The parser discards the "ok" result, so `value` is nil.
- **Also affects `sum`:** one such line in a list crashes `sum`, instead of giving the documented "line N" error.
- **Library callers:** `amount.Parse` itself panics on `1 08/16 in`. For `09/10 in` it returns an unusable amount with no error.
- Leading zeros outside a fraction work (`007 s`, `08 m`, `010.5 m`, `010 1/2 in`). The tests only cover that case, so they miss this.
- **Fix:** parse the numerator and denominator separately with `big.Int.SetString(x, 10)`, then use `SetFrac`. In a scratch copy this corrected all five inputs and the existing tests still passed. I did not change your project.

**What I checked**
- **Build and tests:** the build, `go vet`, `gofmt` and `go test -race` are all clean. Coverage is 93–98% in the three library packages. The tests also run every console example in the README and docs.
- **Independent comparison:** I ran about 6,000 random `convert`, `add`, `round` and `break` commands through the built program. They covered all units, rounding modes and 0–30 decimal places, and I compared them with a separate exact-fraction model in Python. There were no mismatches. The generator never produced leading-zero fractions; I found that bug by reading the code.
- **By hand:**
  - the README's `sum` example
  - negative and Unicode-minus amounts
  - options before and after amounts
  - wrong-case units and malformed input
  - a directory given as the file
  - a full disk on output (exits 1, as documented)

I removed my temporary files, and the project's git status is clean.

```json
[
  {
    "file": "amount/parse.go",
    "line": 86,
    "problem": "Fractions whose numerator or denominator has a leading zero are parsed as octal by big.Rat.SetString, giving silently wrong values, or a nil-pointer panic when the digits include 8 or 9 because the ok result is discarded.",
    "evidence": "`quanta convert \"010/3 in\" in` prints 2.666667 in (correct: 3.333333) with exit 0; `quanta convert \"1/010 in\" in` prints 0.125 in (correct: 0.1); `quanta convert \"09/10 in\" in`, `\"1 08/16 in\"` and `\"1/08 in\"` panic with SIGSEGV in math/big.(*Rat).Mul/Add, and a `1/08 m` line crashes `quanta sum`. Parsing both parts in base 10 in a scratch copy fixed all five convert inputs and the existing tests still passed."
  }
]
```
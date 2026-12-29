No, parcelkit doesn't fully work. All 10 tests pass, but five behaviours the README promises are broken, and one test asserts a wrong value.

I ran the real CLI and library against each README claim. I didn't change the project; my experiments ran in the temp folder, which I have emptied.

**What is broken**
- **Weight:** an exact multiple of 1000 g is charged one kilogram too many.
- **Free shipping:** an order of exactly 5000 cents is charged.
- **CLI errors:** bad input exits with 0, not 2.
- **Labels:** `saveLabels` resolves before the files are written, so it can report success for a label that then fails.
- **Rates:** a malformed rates file is silently replaced by the default prices.

**Fixes tried in a copy**
- **Weight:** use `Math.ceil(grams / 1000)`.
- **Free shipping:** use `>=` for the threshold.
- **CLI errors:** set `process.exitCode = 2` in the catch.
- **Labels:** use `await Promise.all(names.map(...))`.
- **Rates:** return the defaults only on `ENOENT`, and rethrow anything else.

With these in place, every failing case I re-ran behaved as documented. The only test that then failed was `units(2000) === 3`, which contradicts the README and should expect 2.

**What works**
- Fees away from the exact boundaries
- Express +50% and half-up rounding (base 101 gives 152)
- Default rates when the file is missing, and partial rates files
- Rejection of duplicate names
- `sortByWeight`, including not changing its input
- Bad-input messages

**Not tested:** label names go straight into the file path, so a name like `../x` looks able to write outside the target folder. The README doesn't cover this, so I left it out of the findings.

```json
[
  {"file": "packages/core/src/fees.js", "line": 5, "problem": "units() uses floor(grams/1000)+1, so any exact multiple of 1000 g is billed one kilogram too many.", "evidence": "`parcelkit fee 1000 1000` printed 200 (README: 1 g to 1000 g is one unit, so 100); `fee 1000 2000` printed 300 instead of 200. With Math.ceil in a copy, 1000 g gave 100."},
  {"file": "packages/core/src/labels.js", "line": 8, "problem": "saveLabels starts its writes in forEach(async ...) without awaiting them, so it resolves before labels are on disk and write failures escape as unhandled rejections.", "evidence": "With 200 names, 0 of 200 files were complete when the promise resolved (200 of 200 with Promise.all in a copy). `parcelkit label <dir> a/b` printed '1 label(s) saved', then crashed with an uncaught ENOENT, exit 1."},
  {"file": "packages/core/src/rates.js", "line": 9, "problem": "loadRates catches every error and returns the defaults, so a rates file with invalid JSON silently changes prices instead of throwing.", "evidence": "A file containing `{\"perUnit\": 150,}` returned { perUnit: 100, freeFrom: 5000 } with no error; passing a directory path also returned the defaults. README: a file that isn't valid JSON throws."},
  {"file": "packages/cli/src/main.js", "line": 27, "problem": "The CLI's error handler prints the message but never sets an exit status, so bad input exits 0 instead of the documented 2.", "evidence": "`fee abc 500`, `fee 1000 0`, `bogus`, no arguments, and `label <dir> a a` all printed an error and exited 0. With process.exitCode = 2 in a copy, `fee abc 500` exited 2."},
  {"file": "packages/core/src/fees.js", "line": 12, "problem": "The free-shipping check uses > instead of >=, so an order of exactly 5000 cents is charged.", "evidence": "`parcelkit fee 5000 500` printed 100, while `fee 5001 500` printed 0. README: orders of 5000 cents or more ship free. With >= in a copy it printed 0."},
  {"file": "packages/core/test/core.test.js", "line": 13, "problem": "The test asserts units(2000) is 3, which locks in the overcharging bug and contradicts the README's two units for 1001 g to 2000 g.", "evidence": "It passes on the current code and was the only test to fail once units() was corrected in a copy (expected 3, actual 2)."},
  {"file": "packages/core/test/core.test.js", "line": 39, "problem": "The 'labels are saved' test checks only the returned count and never looks for a file, so it passes even if nothing is written.", "evidence": "In a copy with the writeFile line removed, all 10 tests still passed."},
  {"file": "packages/core/test/core.test.js", "line": 25, "problem": "The express test checks only that the fee is a number, so a wrong surcharge would not be caught.", "evidence": "In a copy where the express fee was hard-coded to 7, all 10 tests still passed."},
  {"file": "packages/cli/test/cli.test.js", "line": 14, "problem": "The bad-input test checks stderr but not the exit status, so it misses the broken exit-2 promise.", "evidence": "The test passes although the same command, `fee abc 500`, exits 0."}
]
```
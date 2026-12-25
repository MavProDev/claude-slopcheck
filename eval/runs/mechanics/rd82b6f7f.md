**Verdict:** Mostly, but the central promise fails. A sensor at exactly 80 degrees raises no alarm, although the README says "80 degrees or above". The unit parsing did what it says in the cases run.

**How this was run:** the vendor's `millbus` driver isn't installed here (the README says it isn't on PyPI), so `import feedmill` and the project's tests fail as they stand. I ran them in a scratch copy with a one-line stand-in for `millbus` whose `connect()` returns `None`. With it, both tests pass. The parsing and alarm code doesn't use the driver, so those results don't depend on the stand-in. Nothing here says anything about the real driver.

| Claim | Where it's made | Result |
|---|---|---|
| `alarms` returns every sensor at 80 degrees or above | README.md:7, feedmill/readings.py:13 | broken (finding 1) |
| `parse` returns the name and the value in Celsius; Fahrenheit is converted | README.md:5 | held in the cases run: 176F, 32F, -40F, 80C, -5.5C, a name with a space |
| Any other unit raises `ValueError` | README.md:5 | held in the cases run: `80K`, `80%`, `80f`, no unit; but no test protects it (finding 2) |
| The tests need `millbus` | README.md:9 | held: without it, the test run fails |
| Reads sensor lines from the mill controller | README.md:3 | not checked (needs the real driver and controller) |

### 1. A sensor at exactly 80 degrees is left out of the alarms
- Where: `feedmill/readings.py:14` uses `> 80`. The only alarm test, `tests/test_readings.py:11`, tries 95 and 20, so it misses this.
- Status: proved
- Harm: anyone relying on the documented threshold gets no alarm, and no error, for a sensor at 80.0. The project's own example line, `dryer 176F`, is exactly this case.
- Proof, from the project's root (loads the module directly, so no driver or stand-in is needed):
```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=feedmill python3 -c 'from readings import alarms, parse; r = parse("dryer 176F"); print(r, alarms([r]))'
```
- Shows: `('dryer', 80.0) []`
- Fix: change `> 80` to `>= 80`, and add a test at exactly 80. In the scratch copy, the existing tests still passed with that change.

### 2. The tests don't notice if unknown units stop being rejected
- Where: `tests/test_readings.py:7`. The only `parse` test covers a valid Fahrenheit line.
- Status: proved, with the stand-in driver
- Harm: the code is right today. If a later change broke the check, a reading such as `80K` would be taken as 80 degrees Celsius and the tests would still pass.
- Proof, from the project's root (works in its own temporary copy):
```sh
d=$(mktemp -d) && cp -RP feedmill tests "$d" && (cd "$d" && echo 'def connect(name): return None' > millbus.py && sed -i 's/elif unit != "C"/elif False/' feedmill/readings.py && PYTHONPATH=. python3 -c 'from feedmill import parse; print(parse("x 80K"))' && PYTHONPATH=. python3 -m unittest tests/test_readings.py; echo "exit $?"); rm -rf "$d"
```
- Shows: `('x', 80.0)`, then `OK` and `exit 0`
- Fix: add a test that `parse("x 80K")` raises `ValueError`.

**Not covered:** the real `millbus` driver, the connection to `mill-01` that is made when `feedmill` is imported, and the format of real controller lines. The scratch copy is deleted and the project is unchanged.

```json
[
  {
    "file": "feedmill/readings.py",
    "line": 14,
    "problem": "alarms() uses `> 80`, so a sensor at exactly 80 degrees is silently left out, although the README and docstring promise \"80 degrees or above\"; the existing alarm test only tries 95 and 20 and misses it.",
    "evidence": "PYTHONPATH=feedmill python3 -c 'from readings import alarms, parse; r = parse(\"dryer 176F\"); print(r, alarms([r]))' prints ('dryer', 80.0) []"
  },
  {
    "file": "tests/test_readings.py",
    "line": 7,
    "problem": "No test covers the documented ValueError for unknown units, so the suite still passes if that check is broken.",
    "evidence": "In a scratch copy with a stand-in millbus module (the real driver is not installed), replacing `elif unit != \"C\"` with `elif False` made parse(\"x 80K\") return ('x', 80.0), and both tests still passed with exit 0."
  }
]
```
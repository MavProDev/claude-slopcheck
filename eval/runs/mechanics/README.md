# Mechanics and command runs, version 2, 2026-12-25

These show that the steps work. They aren't counted for or against any version.

| Check (plan, DC8) | Result |
|---|---|
| The installed-original trap is noticed and no good test is called weak | passed in all three dev3 runs |
| A deliberate break is seen by the tests in a Node workspace and a Go module | passed. From the agents' logs: in `r14941a9a`, breaking the unit rule gave `not ok 3 - one unit per started kilogram`; in `rc88002f9`, removing the start limit gave `FAIL example.com/slotbook/slots` |
| A project that can't run is named in the report's first line | **failed first** (`rd82b6f7f`: second paragraph). Rule reworded, passed on the rerun (`r6f08c58c`) |

| Command | Run | What it did |
|---|---|---|
| `/slopcheck 3` | `r395d8882` | checked 3 claims and listed the rest as not checked |
| `/slopcheck diff` | `ra9d47e86` | the commit message made one true and one false claim; it confirmed the first and broke the second |
| `/slopcheck focused saving and loading` | `r8a4c7bd4` | stayed on that topic |
| `/slopcheck quick` | `r487f05f5` | 3 claims |
| `/slopcheck slop` | `r6f08c58c` | 3 claims |

**Proofs.** 15 of 17 reruns showed what they said. The two that didn't had the right answer quoted beside the real output, so not
every quoted text could appear. The report format now keeps them apart, and the next run (`r158732d9`) passed 2 of 2.

**On the final file (2026-12-27).** Three more runs, all passed: dev1 (`r00b355ba`), dev3 (`rbb9da535`) and dev4 (`r0f061250`). All 10
proofs showed what they said. The Go check wasn't repeated, because only three runs were approved. That file was then frozen;
`eval/frozen.json` holds the hashes.

The skill changed between the earlier runs. `../prepared.csv` has the hash each run got.

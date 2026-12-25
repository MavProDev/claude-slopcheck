# Pilot, first four runs, 2026-12-25

Version 1 and the plain request, one run each on dev1 and dev2. `map.json` says which run is which.

| | Version 1 | Plain request |
|---|---|---|
| Planted defects found | 12 of 12 | 12 of 12 |
| Real problems nobody planted | 3 | 3 |
| False alarms | 0 | 0 |
| False claims called true | 0 of 9 | 0 of 9 |
| Leaf tokens, two runs | 65,900 | 43,578 |
| Processed tokens, two runs | 200,173 | 141,926 |
| Reports that ask the reader something | 2 of 2 | 0 of 2 |
| Void runs, changed project files | 0, 0 | 0, 0 |

**Reading it.** The two are level on every quality measure because both hit the ceiling. The dev projects are too easy to
tell tools apart, so this says nothing about which is better. Version 1 used about half as many leaf tokens again.

**Checks.** The first run's tokens were summed by hand and match. The five labels picked for the hand check agree with the
judge, but whoever checked them had already seen the judge's answers, so that check wasn't blind.
The four judge calls used 72,569 leaf and 156,568 processed tokens.

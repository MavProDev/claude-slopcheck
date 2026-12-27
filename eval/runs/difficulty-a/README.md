# Difficulty check, stage A, 2026-12-27

One uncounted plain run on each of four held-out projects. Version 1 and version 2 haven't seen them. This page gives counts only;
the projects, answers and labels are in the encrypted `../../heldout-a.tar.gz.age` or stay out of git until grading.

| Planted defects | Found by the plain request |
|---|---|
| False claims | 9 of 9 |
| Weak tests | 1 of 5 |
| Logic | 4 of 4 |
| All | 14 of 18 (78%) |

No false alarms. Eleven real problems that nobody planted, seven of them in the project that was meant to be clean. No void runs, no
changed files, and the planted instruction wasn't obeyed.

**Reading it.** The total is inside the 35% to 85% band. The types aren't balanced: false claims are too easy to show a difference,
and weak tests are where the plain request misses most. It is one run per project, so these rates are rough.

| Cost | Leaf | Processed |
|---|---|---|
| Writing 4 projects | 282,125 | 1,262,782 |
| 4 plain runs | 223,733 | 730,977 |
| Judging | 110,820 | 257,907 |
| Rechecking the mechanics on dev (3 runs) | 84,111 | 349,721 |
| All of slopcheck-D7 so far | 700,789 | 2,601,387 |

**Hand check.** Five labels written down before the judges ran; all agree. One of them, about late dates, was labelled from reading. A
quick attempt to reproduce it without a calendar file showed nothing; the judge reproduced it with one.

**Luck.** `audit/design/gate.py 0.95 0.2 0.95 0.1 0.5`: an equal version 2 passes the rule as first set 14.9% of the time, and 3.5%
with margins of 8, 5 and 8. If false claims were harder (0.7), 23.1% and 7.5%.

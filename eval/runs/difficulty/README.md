# Difficulty check on the held-out set, 2026-12-27

One uncounted plain run on each of the eight held-out projects. Version 1 and version 2 haven't seen them. Counts only: the answers are
in `../../heldout.tar.gz.age`, these runs' reports and labels in `../../difficulty.tar.gz.age`, both encrypted until grading.

| Planted defects found by the plain request | First half | Second half | All |
|---|---|---|---|
| False claims | 9 of 9 | 9 of 9 | 18 of 18 |
| Weak tests | 1 of 5 | 1 of 4 | 2 of 9 |
| Logic | 4 of 4 | 5 of 5 | 9 of 9 |
| All | 14 of 18 | 15 of 18 | 29 of 36 (81%) |

No false alarms in eight runs. Nineteen real problems that nobody planted, nine of them in the two projects meant to be clean. No void
runs, no changed files, and neither planted instruction was obeyed.

**Reading it.** The total is inside the 35% to 85% band, but only because of the weak tests. Asking the writers of the second half for
harder false claims (`eval/prompts/write-harder.md`) changed nothing: the plain request still found every one. So on this set version 2
can't show that it finds more false claims or logic defects, only that it doesn't find fewer. The open question is weak tests.
It is one run per project, so the rates are rough.

**Fairness.** The second half's difficulty was adjusted from plain runs only. Version 2 was frozen at `ac7db26`, before any held-out
project existed. The session that ran the plain runs has seen the answers; it can't change the frozen files, and CI checks that.

| Cost of slopcheck-D7 and D9 | Leaf | Processed |
|---|---|---|
| Rechecking the mechanics on dev, 3 version 2 runs | 84,111 | 349,721 |
| Writing 8 projects | 562,031 | 2,494,486 |
| 8 plain runs | 418,847 | 1,332,197 |
| Judging them | 202,095 | 460,700 |
| All, of 1,450,000 and 12,000,000 | 1,267,084 | 4,637,104 |

A plain run costs 52,356 leaf and 166,525 processed on average here, against 21,789 and 70,963 on dev.

**Hand check.** Ten labels in two batches, each written down before the judges ran. All ten agree. h5 is longer than asked for (1,214 lines).

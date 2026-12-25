# Pilot, version 2, 2026-12-25

First draft of version 2 (`SKILL.md` sha256 `3057ffe1…`), one run each on dev1 and dev2. The first four runs are in `../pilot-a`.

| Two runs per arm | Version 1 | Plain request | Version 2 |
|---|---|---|---|
| Planted defects found | 12 of 12 | 12 of 12 | 12 of 12 |
| Real problems nobody planted | 3 | 3 | 8 |
| False alarms | 0 | 0 | 0 |
| False claims called true | 0 of 9 | 0 of 9 | 0 of 9 |
| Reports that ask the reader something | 2 of 2 | 0 of 2 | 0 of 2 |
| Leaf tokens | 65,900 | 43,578 | 62,200 |
| Processed tokens | 200,173 | 141,926 | 254,922 |

**Reading it.** All three hit the ceiling on planted defects, so this doesn't show that any of them is better. Version 2 found more
unplanted problems, 6 of its 8 being tests that can't catch a break. It also cost the most processed tokens: about 1.8 times the
plain request and 1.3 times version 1.

**Proofs.** All 20 were rerun and showed what they said: 12 on the project only, and 8 on the fixed twin too, because nobody had
planted, and so fixed, those problems. The judge called all 8 real.

**Hand check, blind this time.** Five labels were written down before the judges ran (`my-labels.json`). All five agree.

**Proof judge.** Added after the review of PR 4. `dev1-proofs.json` and `dev2-proofs.json` hold its answers. It accepted all 20 real
proofs and rejected the three bad ones slipped in to test it (90 to 92: a source search, a proof of something else, and an edit
that matched nothing).

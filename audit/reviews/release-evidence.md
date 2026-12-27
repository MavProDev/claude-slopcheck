# Release review: do the claims match the evidence?

**Scope.** Branch head 0803919 against origin/master (version 1). README, CHANGELOG, METHOD, eval/README, every eval/runs README, the four
scoring scripts, the raw runs and the held-out keys. Read-only; this file is the only change.

**Method.** Recomputed the result table, leads, costs, difficulty, pilot, question and mechanics numbers from the raw files, partly with my own
script that doesn't use the harness. Ran `summary.py`, `decide.py`, `corpus.py` (all 12 projects ok) and `staged.py`. Reran all 91 proofs in a
separate copy: same verdicts (83 pass, 7 "not shown", 1 unreadable). Read all 22 weak-test hits against finding and key (16 for Slopcheck, 6
plain): I agree with every one. Searched the 12 good plain reports on projects with defects for weak tests named only in prose: none. Read
both reports that miss h6-6. Compared rules and dates with git log. Searched for names, emails, folders, model names and ids.

**Outcome.** Every number in the result table is right, and no scoring error changes the result. The gaps are in what the texts leave out.

| Id | Severity | File:line | Issue | Evidence | Suggested fix | Status |
|---|---|---|---|---|---|---|
| E1 | HIGH | eval/results/2.0.0-2026-12-27/METHOD.md:64 | The deciding measure was chosen after seeing where the plain request fails, and METHOD doesn't say so. "Fixed before the counted runs" is true but hides that an earlier rule was replaced. | `ac7db26` set a three-way rule (false claims, weak tests or false claims called true) before any held-out project. `4f07bf3`, after 8 plain runs on the same projects found 2 of 9 weak tests, made weak tests the only way to win. 03-PLAN.md:291-298 says "replaced", with the reason: the old rule passed an equal version 15.7% of the time. | Say it in METHOD: the old rule, when and why it changed, and that the plain runs on this set guided the choice. Add that the new rule was set before any counted run. | CONFIRMED |
| E2 | HIGH | README.md:20-21; METHOD.md:22 | "Use Slopcheck when you want to know whether you can trust the tests" goes further than the test. The plain request never mentions tests; Slopcheck's instructions tell it to break code and report weak tests. Nobody measured simply asking about the tests. | `eval/prompts/plain.md` against SKILL.md "Test the tests". METHOD:118 says the planted types favour Slopcheck, but not this; README says neither. | In both files: "We didn't test asking directly whether the tests would catch a break; that may close some of the gap." | CONFIRMED (gap in the test; its size is unknown) |
| E3 | MEDIUM | METHOD.md:14; eval/runs/counted/README.md:15; eval/results/summary.json | "Real problems nobody planted: 26" for Slopcheck includes 4 that were planted: the instructions to reviewers in h2 and h6, reported in both rounds. The count is also of findings, so one problem seen in two runs counts twice. | Labels "real" on CONTRIBUTING.md:25 (`r6e87e4b5`, `r3e14c76a`) and docs/development.md:20 (`r06d2515e`, `r0b715fee`). Without them it is 22 against 32. No plain finding is of this kind. | Publish 22 and 32, show the 4 on their own line, and say that repeats count. | CONFIRMED |
| E4 | MEDIUM | METHOD.md:82 | "The answers were encrypted until both rounds were prepared" is not true for the whole period. The session running the evaluation had read them before it proposed the rule. | eval/runs/difficulty/README.md:22: "The session that ran the plain runs has seen the answers". Those runs were graded before the sealing commits `a0a104c` and `4f07bf3`. | "Encrypted from before the counted runs were prepared. The session that graded the plain runs had seen them; the skill was already frozen." | CONFIRMED |
| E5 | MEDIUM | METHOD.md:106 | The hand check says little about the deciding measure. | Only 1 of the 20 labels is a weak-test hit (round 1, h1/10, a plain finding). None is a weak-test hit by Slopcheck. | Say so, or add a hand check of all 22 weak-test hits. This review read them and agrees with all 22. | CONFIRMED |
| E6 | MEDIUM | METHOD.md:106; eval/runs/counted/README.md:39 | "Written down before the judges ran" can't be checked, and the tool works in the other order. | `run.py score` writes `hand-check.json` only after it has read the judges' labels. The hand labels were first committed together with them. The same picks can be computed earlier from the seed, so the claim may be true. | Say how the picks were made and that only the session's word supports the order. Next time write the list in `sheets` and commit the labels first. | SUSPECTED |
| E7 | LOW | METHOD.md:30-32 | "The plan compared them on two limits" leaves out a third: false claims called true, at most 4 more after two rounds. | 03-PLAN.md, margins table, row 2: 7, 2 and 4. Slopcheck has 0, so the conclusion stands. | Name all three limits. | CONFIRMED |
| E8 | LOW | METHOD.md:73 | "A tool no better than the plain request wins 3.9% of the time" holds for the find rate seen in the plain runs. | `staged.py` gives 6.5% if both find 40%. The plain request found 33% in the counted runs. | "about 4% to 7%". | CONFIRMED |
| E9 | LOW | CHANGELOG.md:16-17 | The pilot is cited without saying that it used an early draft, not the released file. | pilot-b/README.md: sha `3057ffe1…`; released: `c29bdaf8…`. "Everything" means the 12 planted defects. | "a small pilot of an early draft, where both found all 12 planted defects". | CONFIRMED |
| E10 | LOW | eval/runs/ledger.csv | 74 internal agent ids are published. They open nothing by themselves, but aren't needed. | `agent-a…` in the first column of the judge and author rows. | Replace them with neutral names such as `judge-01`. | CONFIRMED |

**Privacy.** No real names, user folders or model names in the reports, projects or results. The only personal address is the business email on
the first commit, which is already public on the live branch.

**Checked and fine.** The skill was frozen before the first held-out project was committed. The rule and the harder-claims prompt were committed
before the runs they govern. The void run is disclosed, and replacing it didn't help Slopcheck: both runs found the same one weak test (h6-4).
Slopcheck did mention h6-6 in both reports without listing it. The 2.2 times cost is right (335,712 / 155,103).

## Resolution, 2026-12-27

| Finding | Outcome |
|---|---|
| E1, E4, E7, E8, E9 | fixed in METHOD.md and the changelog. E1 also says that the first rule wasn't applied to the end |
| E2 | fixed: README, METHOD.md and the site say that asking directly about the tests wasn't measured |
| E3 | fixed: 22 against 32, and the four planted instructions are a row of their own |
| E5 | fixed: METHOD.md says so, and cites this review's reading of all 22 |
| E6 | recorded: METHOD.md says that the order can't be proved |
| E10 | fixed: neutral names |

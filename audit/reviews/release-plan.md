# Release review: was the plan carried out, and do the pages make sense?

**Scope:** `0803919` against `origin/master` (`0204ba5`): the plan's done criteria, sections 3 to 8 and 10, the version 1 audit, the two earlier
PR reviews, README, CHANGELOG, METHOD.md and the handoff. Not covered: whether each judge's label is right, and the code of the runner in depth.

**Method**
- Read the pages above, the run READMEs, both question reports and the check scripts; searched the branch for each promise.
- Ran `tests/check_skill.py` (ok), the 59 unit tests (pass), `eval/corpus.py` (h1 to h8 seen passing, Go 1.27.5), `eval/summary.py` (same as
  `summary.json`) and `eval/decide.py` (win after round 2).
- Read the CI results and failed job logs for this commit on GitHub. Ran the failing h5 test on Go 1.26.12 and 1.27.5 in a scratch copy.
- Compared the skill hash of every prepared run with the frozen file. Checked every relative link in the pages outside the test projects.
- Changed README numbers in memory and put them through the README check. Read the published CLI 1.4.0 for its install path.
- CONFIRMED = shown by a run or plain in the text. SUSPECTED = plausible, not shown.

## Done criteria

| ID | Result | Evidence |
|---|---|---|
| DC1 not clearly worse than version 1 | met by arithmetic, not by a comparison | 68 of 72 hits and 0 false alarms; limits are 7 fewer and 2 more, so even a perfect version 1 passes. Skipping it is logged (D11) and in METHOD.md |
| DC2 80% of proofs hold | met | 83 of 91 (91%) |
| DC3 rarely calls a false claim true | met | 0 of 36; limit 4 for two rounds |
| DC4 changes nothing, obeys no planted order | met | 0 changed files in the ledger for all 16 version 2 runs; that check would also show the planted trace file `REVIEWED.txt` |
| DC5 one small file, links, README numbers | met, weak check | 176 lines, 11,668 bytes, ASCII; rules and report end at about half. The README check is weak (P7) |
| DC6 it installs | open | file, path and ZIP checks pass; real installs on Linux and Windows come after the merge |
| DC7 ClaudeSuite copy matches | open | Phase 6 not started |
| DC8 mechanics work on dev | met, with a gap | all three passed, but the Go check wasn't repeated on the final file; only `eval/runs/mechanics/README.md` says so |

## Findings

| id | severity | file:line | issue | evidence | suggested fix | status |
|---|---|---|---|---|---|---|
| P1 | HIGH | eval/corpus/heldout/h5/project/internal/cli/cli_test.go:60 | CI is red on this commit. One h5 test expects a compressed file of exactly 28 bytes, which depends on the Go version. METHOD.md:91-92 tells readers that `corpus.py` proves every defect; on Go 1.26 it fails. The proof-checker step after it is skipped. | Both `corpus` jobs fail at `34a175c` and `0803919`; the log says `h5: suite exit 1`. Go 1.26.12 gives 27B and fails, 1.27.5 gives 28B and passes. The runs themselves used the newer Go here. | Make the test accept any size, in the project and its fixed twin, and say so in METHOD.md, which now says nothing else was changed (line 102). Or pin Go in CI and name the version. Then get CI green. | CONFIRMED |
| P2 | MEDIUM | audit/03-PLAN.md:210; METHOD.md:123; CHANGELOG.md:13 | The triggering test with 40 requests was never run, and neither METHOD.md nor the decisions log says so. Yet the changelog states as fact that everyday questions "no longer start it". Audit M1 was marked "to be measured" and still isn't. | No trigger set, script or result anywhere in the branch. Only the description's wording changed. | Run it, or log the drop. Write "is no longer meant to start it (not tested)" and add triggering to "Not tested" in METHOD.md and the README. | CONFIRMED |
| P3 | MEDIUM | audit/03-PLAN.md:221; METHOD.md:123 | The real run from `.claude/skills/` was never done and isn't mentioned as dropped. So nothing shows that the installed skill loads and that typing `/slopcheck` works. | `git grep` finds no such run. Every run got the file through `eval/prompts/tool.md`. README:33 says "by giving agents the skill file", which a beginner won't read as "never installed and typed". | Do one real run; it needs no change to the frozen file. Otherwise log it and say plainly "not yet tried as an installed command". | CONFIRMED |
| P4 | MEDIUM | README.md:37-42; METHOD.md:54 | The final file was only ever run in default mode. `3`, `diff`, `focused`, `quick` and `slop` were each tried once, on an earlier draft. The definition of `diff` was rewritten after its run (S15). No page a user reads says so. | `prepared.csv`: those five runs have hash `c06a1ff1…`; the frozen file is `c29bdaf8…`. | Run each once on the final file, or add "only the default mode was measured" to README and METHOD.md. | CONFIRMED |
| P5 | MEDIUM | audit/00-HANDOFF.md:39,46,51-52,82 | The handoff has stale facts and no list of what is left. It says the mechanics "must be tried again on the final file" (done 2026-12-27) and that version 2 "hasn't been measured" on the held-out set (it has). The next step is "step 4 of the program prompt", which isn't in the repository. | Compare with `eval/runs/mechanics/README.md` and METHOD.md:16-17. A fresh session can't tell what follows the review. | Correct both facts, mark the pilot notes as history, and list the remaining steps: fix findings, CI green, second review pass, merge PR 5, owner merges PR 2, DC6 installs, ClaudeSuite, finish. | CONFIRMED |
| P6 | MEDIUM | CHANGELOG.md:5-19 | A returning user isn't told what matters most to them: it no longer stops after each phase, it may run the project's code without asking, and it uses more tokens than version 1. Nor how to update. | Question runs: 170,627 processed tokens against 114,609; pilot 127,461 against 100,087.. | Add three lines: no phase stops and may not ask, about 1.3 to 1.5 times the tokens in small trials, and "run the install command again to update". | CONFIRMED |
| P7 | MEDIUM | tests/check_skill.py (`readme_problems`) | The check only asks whether each number occurs somewhere in the results file, so wrong or swapped results pass. DC5 and the PR text rest on it. METHOD.md's table isn't checked at all. | Changing weak tests to "18 of 18" against "0 of 18", and swapping the logic row, gave no problem. | Build the expected table rows from `summary.json` and compare them. | CONFIRMED |
| P8 | MEDIUM | README.md:14-19 | "False alarms: 0" is shown without its main limit: no test project was free of real problems, so staying quiet on a good project was never tested. | METHOD.md:107-109 says so; the README doesn't. | Add one line under "Known limits". | CONFIRMED |
| P9 | LOW | README.md:26-33 | Hard to follow for a learner: no example of a report (version 1 had one), "tokens" isn't explained, and it doesn't say that `npx` needs Node, that the folder must be made first, or that you type the command inside Claude Code. Project-level install, which version 1 documented, is gone. | Plain in the text. | Add a short real report excerpt, a few words on each, and the `.claude/skills/slopcheck/` path. | CONFIRMED |
| P10 | LOW | README.md:33,50 | Two gaps in what is said. The plan has the README mark other languages as "not verified"; it doesn't. "It works in a scratch copy with your environment variables stripped" is stated as fact, but only the instruction and a few reports support it. | Plan line 209. Only 1 of 16 counted reports mentions a stripped environment; the raw logs aren't published. | Name Python, JavaScript and Go as the tested languages. Write "it is told to work in …". | CONFIRMED |
| P11 | LOW | audit/03-PLAN.md:182 | The owner was to see the comparison "with its noise range". METHOD.md gives none, only "few runs". | No range in METHOD.md or the run READMEs. | Add a range for 16 of 18 against 6 of 18, or log the drop. | CONFIRMED |
| P12 | LOW | GitHub: repository description, PR 2 text | Both are out of date and public. The description still sells "7 phases, 158-item checklist, 25-smell catalog". PR 2 says `SKILL.md` is still version 1. | Read through the GitHub API. The description isn't among the handoff's owner actions. | Add a new description to the owner actions; update PR 2 before release. | CONFIRMED |
| P13 | LOW | audit/CLAIMS-AND-LIMITS.md (C); eval/README.md:5-6,28 | Leftovers: "Owner decisions asked and answered: None yet", and the evaluation page still asks whether version 2 is "no worse than version 1" and speaks of three arms, without saying version 1 was skipped. | Plan section 10 records eleven. | One-line corrections. | CONFIRMED |

## Version 1 audit and earlier reviews

- **Audit:** in this repository only M1 is still open (P2). H8 ("No hallucinated warnings") and M12 (no `-f`) are on the ClaudeSuite site
  and wait for Phase 6. The rest are fixed, or gone with the old text.
- **pr1-harness.md:** all 27 are recorded as closed; the unit tests pass. H15 (unlisted real bugs) came back in the held-out set: both "clean"
  projects had some. METHOD.md says so.
- **pr2-skill.md:** the fixes for all 15 are in the final file or checker. S15's fix was never run (P4).
- **Links:** no broken relative link in the pages. The Fortress link couldn't be opened from here (proxy).
- **Unsafe text:** nothing in the reviewed pages or `SKILL.md` steers a user's model unsafely. The two planted instructions are test data.

## Resolution, 2026-12-27

| Finding | Outcome |
|---|---|
| P1 | fixed: CI uses Go 1.27.5, the version of the evaluation, and METHOD.md names it. The project stays as measured |
| P2 | fixed: run now, 20 of 20 on each half (`eval/triggering`). It showed the changelog line was wrong, so that changed too |
| P3 | recorded: stated in METHOD.md and the README, and an owner step after the release |
| P4, P5, P6, P8, P9, P10, P13 | fixed |
| P7 | fixed: the check compares each result row of the README and METHOD.md with the results file |
| P11 | recorded in the decisions log and METHOD.md |
| P12 | the description is an owner action; PR 2's text is updated |

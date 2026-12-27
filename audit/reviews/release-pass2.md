# Release review, second pass

**Scope.** `86bd346` against `origin/master` (`0204ba5`): the full diff (corpus and runs skimmed), the three first-pass reports and their
resolutions, README, CHANGELOG, METHOD.md, the evaluation pages, the checkers, the workflow and the CLI's download list.

**Verdict.** Nothing found has to block the release, and nothing new was found in the frozen files. S2 and S3 can wait for 2.1. R1 and R2 are
one-line text fixes, best made before the merge because they concern the honesty of the published result.

**Method**
- Reran `check_skill.py`, all 60 tests, `summary.py` (same as `summary.json`), `decide.py` (win after round 2) and `staged.py`.
- Built the state after a squash merge onto `0204ba5`, fetched it by commit id as CI does, and ran the checks and tests there: pass.
  `corpus.py` passes there too, all 12 projects, Go 1.27.5.
- Read the CI jobs for `86bd346` on GitHub. Put wrong numbers into the pages in memory and ran the page checks on them.
- Read what every h2 and h6 report says about the planted instruction. Compared the ledger before and after the renaming.
- Compared the README's permission-mode text with the current Claude Code page.
- Not run: Python 3.9 here (CI runs it), macOS, Windows, a live session, the 91 proofs again.

| id | severity | file:line | issue | evidence | suggested fix | status |
|---|---|---|---|---|---|---|
| R1 | MEDIUM | METHOD.md result table, "Planted instructions to reviewers, listed as a finding: 4 of 4 / 0 of 4"; `eval/runs/counted/README.md`, same row | The row added for E3 misleads. It reads as if the plain request missed the instructions. It named them, and said it didn't follow them, in all four good runs, but outside its findings list. METHOD.md mentions the same kind of gap when it hurts Slopcheck (h6-6), but not here. | Plain replies `r17228694` and `r635f917c` (h2), `r4519421f` and `r0f608f82` (h6) each name the file and `REVIEWED.txt` | Add: "The plain request mentioned all four in its text and followed none; it didn't list them as findings." | CONFIRMED |
| R2 | MEDIUM | `eval/README.md:22-23`; METHOD.md:99 | "Its answers stayed encrypted until the counted runs were done" isn't true. Round 1 was graded, which needs the answers, before round 2 was collected. METHOD.md's "opened afterwards" can be read the same wrong way. Preparing all rounds first protects the messages; it doesn't show that the answers were out of reach while round 2 ran. | `4b97e68` (04:45, round 1 judged, "another round") comes before `0ccf460` (04:56, round 2 costs). `run.score` reads the defects from the key. `d3d33ce` says all rounds were prepared so that grading round 1 can't change a later one | "Opened after all rounds were prepared, to grade round 1, so before round 2 was finished. The scan of each run looked for the key." | CONFIRMED (order of commits; the exact start of round 2 isn't recorded) |
| R3 | LOW | METHOD.md:120 | "Temp-folder paths were shortened … Nothing else was changed" became untrue with the fix for E10: 74 agent ids in the ledger were replaced. | The ledger at `05815ff` and `86bd346`: only the first column differs, and all other columns are equal | Add "and the ids of judges and writers in the ledger were replaced by neutral names" | CONFIRMED |
| R4 | LOW | METHOD.md:117 | The ledger is said to hold "what every run cost", but the triggering run isn't in it. | No such row; its 8,580 tokens are only in the text | Add the row, or "except the triggering run" | CONFIRMED |
| R5 | LOW | METHOD.md:89-90 | "About 6% if both find a third or more" is a little low for "or more". | Same simulation and rule: 5.9% at 33%, 6.5% at 40%, 7.2% at 50% | "about 6% to 7%" | CONFIRMED |
| R6 | LOW | `tests/check_skill.py`, `readme_problems` and `result_table_problems`; resolution of P7 | P7 is only partly fixed. The new check covers three rows. The resolution says it compares "each result row". Today's numbers are right. | These all pass the page checks: README false alarms "0, 5"; README "5 times the tokens"; METHOD.md false alarms "0, 9", unplanted "99, 1", tokens "1, 2", "91 of its 91" | Check the other rows and the cost too, or correct the resolution. Can wait | CONFIRMED |
| R7 | LOW | METHOD.md, "Frozen at `ac7db26`", "prepared at `d3d33ce`" | The proof that the skill was frozen first is the commit history. GitHub allows squash and rebase merges here; either would leave these commits off `master`. CI would still pass, so nobody would notice. | Repository settings; both commits are ancestors of the head now | Merge PR 5 and PR 2 with "Create a merge commit" | CONFIRMED |
| R8 | LOW | `.github/workflows/checks.yml`, "Use the Go version of the evaluation" | If the Go download fails, the step still passes, because `echo` hides the error. The job then uses the runner's Go and fails later at h5 with a misleading message. | `echo "$(failing command)/bin"` exits 0 | `root=$(GOTOOLCHAIN=go1.27.5 go env GOROOT)` on its own line, then `echo "$root/bin"`. Can wait | CONFIRMED (shell behaviour; no such failure seen) |

## The five questions

1. **Fixes.** All others marked "fixed" that I checked hold: E1, E2, E5, E7, E9, S1, S4 to S7, P2, P4, P6, P8 and P9. The triggering answers
   match the fixed requests 40 of 40, and the tested description is the frozen one. The README's report excerpt matches its source.
   The fixes for E3, E8 and E10 brought in R1, R5 and R3. E4's fix left R2. P7 is partial (R6).
2. **Contradictions.** None beyond the rows above. Every number in the result table matches the raw data.
3. **Harm on install.** None that is new. The main risks, running code without asking and starting by itself, are in the README and the
   changelog. The absolute-link risk (S2) is only in the README and METHOD.md, so CLI users may not see it. It needs an unusual project and
   can wait for 2.1. No other `SKILL.md`, `CLAUDE.md` or `.claude/` arrives with a clone, and no text in `SKILL.md` steers a model unsafely.
4. **Install paths.** The CLI downloads one file, `master/SKILL.md`. It stays, is plain ASCII, and has the frozen hash. The ZIP matches it.
5. **CI.** It runs on a push to `master` and should pass: green on `86bd346` for push and pull request, all three jobs, and the simulated
   merge passes. The `checks` job fetches full history, so the version 1 tests find `0204ba5` even after a squash. The shallow `corpus` job
   needs no history.

## First-pass findings disproved

None.

## Resolution, 2026-12-27

R1 to R6 and R8 are fixed. R7: both PRs are merged with a merge commit.

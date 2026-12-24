# 02 — Research

Evidence: `audit/evidence/A1-…` (F and P items) and `A2-…` (E and X items), all fetched 2026-12-24 unless noted.

## 0. Headline findings

1. **Claude Code now has its own bug finder.** `/code-review` looks for correctness bugs in a change (F1, F2), `/simplify`
   does cleanups (F8), `/verify` runs the app (F7), and ultrareview reproduces its findings in the cloud (F6). A second
   generic "find bugs in this code" skill has little reason to exist.
2. **A narrower gap remains.** Nothing we found in those docs describes checking a whole project's claims (does the
   README hold up?) or proving the tests by breaking the code on purpose. There is partial overlap: `/code-review` also
   takes a path and can show older bugs with a flag (F2, F3), `/verify` checks that a change does what it should (F7),
   the official `pr-review-toolkit` compares comments with code and judges tests by reading (F12), and `/run` and the
   `superpowers` plugin push for evidence while work is in progress (F13).
3. **That gap is where AI-written code is known to fail.** Tests that lock in the bug (E3, E4), green builds with the
   error still swallowed in synthetic traps (E5), and tests gamed on deliberately impossible tasks (E6).
4. **Re-reading is not verification.** The old Phase 5 relies on it; the evidence favours outside feedback (E7). A
   failing run is outside feedback. It should go through a real entry point: unit-only reproductions held up 4 times in
   18, end-to-end ones 82% of the time, in one study's sample of 100 (E8).
5. **Machines should do the machine's part.** Type checkers catch invented calls in typed code, though not in untyped code (X1, X1b). Breaking the code on
   purpose exposes empty tests (X3).

## 1. Gap matrix

| R | Finding | Change | Source |
|---|---|---|---|
| R0 | First-party review centres on changes | Reposition: Slopcheck checks *claims* and proves each result by running it. Don't claim to beat the built-ins, which the evaluation doesn't test. Point to `/code-review`, `/simplify`, `/verify` and `/fortress:fortress` for their jobs | F1–F8, F11, F12 |
| R1 | Published patterns: misread intent, missing corner cases, invented objects, incomplete code | Replace 158 items with a short list of defect types; mark our own heuristics as ours | E1, E2, E5 |
| R2 | Type checkers catch invented calls in typed code only | Run the project's own checks first | X1, X2 |
| R3 | A few targeted mutants are useful | Break the code behind each important claim, in a scratch copy, and see whether a test fails | E9, X3 |
| R4 | Framework rules change with versions | Drop all remembered framework and chain rules; read the installed version's source or docs instead | audit M7 |
| R5 | Self-review without outside feedback is weak | Results are *proved* (ran it) or *read only*; no confidence from repetition | E7, E8 |
| R6 | Size, upload and compaction limits | One file, about 200 lines, spec keys only | P1, P2, P3 |
| R7 | No fitting external benchmark | Own corpus, with bugs proven by failing runs | A2 |

## 2. Status of the B claims

| ID | Status |
|---|---|
| B1 | resolved, true (F1) |
| B2 | alias confirmed (P6); the cmd.exe half is unverified. Fix: the site note already used for Enhance ("For a Mac or Linux shell. On Windows, use the npx command above.") |
| B3 | moot: those rules are dropped |
| B4 | moot: dropped |
| B5 | supported by X1 for a small typed sample; not claimed more broadly |
| B6 | unverified for this skill; the design uses running code instead |
| B7 | unverified; the eval compares the long and the short version |
| B8 | true here: the nesting depth is 1. The skill must not depend on starting agents |

## E. Could not verify

| What | Why | What would settle it |
|---|---|---|
| Whether local `/code-review` runs code | its page doesn't say | a documented statement |
| cmd.exe and `~` | no Windows machine | a `windows-latest` job; not needed if the site sends Windows users to `npx` |
| Desktop app and claude.ai upload behaviour | needs the owner's account | an optional owner check |

## F. Owner decisions raised

Positioning, from R0: (a) build on the first-party commands, (b) interoperate, (c) compete, (d) retire.
**Recommendation: (b).** Keep Slopcheck, give it the job the built-ins don't describe, and send users to the built-ins
for theirs. (c) fails on an official, maintained tool. (d) would drop the gap in headline 2.

**Verdict: MODERNIZE**, as a rebuild that ends up much smaller.

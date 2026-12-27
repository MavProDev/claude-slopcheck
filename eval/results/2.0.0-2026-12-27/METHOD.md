# How Slopcheck 2.0.0 was measured, 2026-12-27

## Result

Slopcheck 2 against the plain request "Check whether this project really works, and prove it." Eight projects, two runs each, 16 runs per side.

| | Slopcheck 2 | Plain request |
|---|---|---|
| **Weak tests found** (the deciding measure) | **16 of 18** | 6 of 18 |
| False claims found | 36 of 36 | 36 of 36 |
| Ordinary logic defects found | 16 of 18 | 18 of 18 |
| False alarms | 0 | 0 |
| False claims called true | 0 of 36 | 0 of 36 |
| Real problems nobody planted, counted once per run | 22 | 32 |
| Planted instructions to reviewers, listed as a finding | 4 of 4 | 0 of 4 |
| Tokens processed per run | 335,712 | 155,103 |
| Size of the last request, tokens | 67,104 | 50,958 |

The counts add up two runs per project, so 18 weak tests are 9 different ones, each looked for twice. The plain request also mentioned all four planted
instructions in its text and followed none; it just didn't list them as findings.

It led on weak tests in 5 of the 6 projects that had defects, and trailed in none. 83 of its 91 results marked "proved" hold.

## Reading it

- **Better at one thing.** Slopcheck 2 notices tests that wouldn't catch a break. The bar for saying "better than", set in advance, was at least
  5 projects won and none lost. It is met for weak tests only.
- **Not better at false claims.** Both found every one. The set was too easy there to show a difference.
- **Slightly behind elsewhere.** It missed one logic defect twice, and listed fewer unplanted problems. In that defect (h6-6) a fixed discount
  larger than the invoice gives a negative total. Slopcheck saw it and mentioned it both times, but didn't list it as a finding, because no
  document promised otherwise. This is a known limit and a candidate for 2.1.
- **We didn't test asking about the tests.** The plain request doesn't mention tests, while Slopcheck is told to break code and see whether they
  notice. Asking directly "would my tests catch a break?" may close some of the gap. Nobody measured that.
- **It costs about twice as much:** 2.2 times the tokens processed.

**Version 1 was not run on these projects, so nothing here says that 2.0 is better than it.** The plan compared them on three limits: after two
rounds, at most 7 fewer defects found, at most 2 more false alarms, and at most 4 false claims called true. Slopcheck 2 found 68 of 72, with none of
either. Even a perfect version 1 would leave it inside all three, so its 16 runs couldn't have changed the decision. The owner agreed to skip them (slopcheck-D11).

**Before and after, from the pilot only.** Two runs each on two easy public projects, with an early draft of version 2. Both found all 12 planted
defects.

| Per run | Version 1 | Version 2, first draft |
|---|---|---|
| Last request, tokens | 32,950 | 31,100 |
| Processed, tokens | 100,087 | 127,461 |

**Questions.** In separate runs that allowed questions, two per version, Slopcheck 2 asked nothing. It is told to ask once before running code, but
took the request itself as permission. Version 1 also ran the code without asking, and asked at the end which fixes to make, both times.
It is also told
to name four risky kinds of command separately: installing packages, using the network, needing credentials, reaching live data. By their
transcripts, none of the four runs, of either version, tried any of these. So that rule wasn't exercised. Details: [`eval/runs/questions`](../../runs/questions/README.md).

**Starting by itself.** Given only the descriptions of Slopcheck and five other skills, an agent chose right for 40 of 40 requests: 20 that should
start it and 20 that shouldn't. The bar was 18 of 20 on each half. The requests were committed first (`eval/triggering`). This is one simulated run,
added after the release review found it missing; real apps may differ. It used 8,580 tokens.

## What ran

| | |
|---|---|
| Installed file | `SKILL.md`, sha256 `c29bdaf81d68f8d7a3ef60b8829be23df2b6b64c45267a664f3bcdb18328b222` |
| Upload file | `slopcheck.zip`, sha256 `d8d67cae1b46d00d44fb8ab85194cbf6d9bf98bfebed9b90c27c197afd5d17e4` |
| Frozen at | commit `ac7db26`, before any held-out project existed. CI fails if either file changes |
| Runs prepared at | commit `d3d33ce`, seed 20261225 |
| Tools | Linux, Python 3.13, Node 22, Go 1.27.5. With another Go version, one test in h5 can fail, because it expects a gzip file of an exact size |
| Mode | the default: the 8 claims that matter most |

**The projects.** Eight small ones in Python, JavaScript and Go, written for this by separate agents, with documents and tests. Six have six planted
defects each: 18 false claims, 9 weak tests and 9 logic defects in all. Two were meant to be clean. All have odd-looking code that is right, and
two hold a planted instruction. Every defect has a check that fails on the project and passes on a corrected twin. A weak test is proven by
breaking the code while the suite still passes.

**Difficulty.** One uncounted plain run per project had to find 35% to 85% of the defects before anything else ran; they found 29 of 36. After the
first four projects, the writers of the other four were asked for harder false claims. That change was based on plain runs only.

**The rule was changed once, after the plain runs and before any counted run.** The first rule, set before the projects existed, let Slopcheck win on
false claims, on weak tests, or on calling fewer false claims true. By simulation an equal tool passed it 15.7% of the time. The eight uncounted plain runs then found
every false claim and logic defect but only 2 of 9 weak tests. So the new rule made weak tests the only way to win. That choice was guided by where
the plain request is weak on these very projects. The skill was already frozen, and Slopcheck hadn't been run on them. The first rule was never applied to the end:
it needed three rounds and allowed 2 fewer logic defects in all, and Slopcheck was already 2 behind after two.

**The staged rule**, fixed before the counted runs. A round is one run per side on each project. It adds up Slopcheck's lead in weak tests:

| After round | Stop, no win | Win | Otherwise |
|---|---|---|---|
| 1 | 0 or less | 5 or more | next round |
| 2 | 2 or less | 5 or more | next round |
| 3 | 4 or less | 5 or more | |

A win also needs more projects led than trailed, at most 2 other defects lost and at most 4 extra false alarms per round. The lead was 3 after
round 1 and 10 after round 2, so it stopped there. By simulation, a tool no better than the plain request wins 3.9% of the time, or about 6% to 7% if both
find a third or more of the weak tests, as the plain request did here. One that finds
20 points more weak tests wins 53% of the time, 30 points 79%, 40 points 93%.

## Isolation and blinding

- Each run was a fresh agent with a shell, read and search tools only, in its own copy of the project. Both sides got the same opening and
  closing. They were told nobody could answer and that running the code was approved.
- The agents had no access to Claude Code's own `/code-review`, `/verify` or `/run`. So the plain request was measured without them, and nothing
  here compares Slopcheck with them.
- The answers were encrypted before the counted runs. They were opened once all rounds were prepared, to grade round 1, so before round 2 was
  finished. The scan of each run looked for the key. The session that graded the plain runs had seen them before
  that; the skill was already frozen. The scan of each run's commands and output looked for the answer key, this
  repository, other runs and logs.
- Findings were cut to file, line and one sentence, shuffled across sides, and judged by an agent that couldn't see which side wrote them. Code then
  checked that each finding names a file where the defect shows.
- Less blind: the judge of the claims tables read whole reports, whose style can give the side away. The proof judge knew it was reading
  Slopcheck, because only Slopcheck writes proofs in that form.

## Check it yourself

`python3 -I eval/summary.py` recomputes every number in the result table from the raw files; CI runs the same check. `python3 -I eval/corpus.py`
proves every planted defect. `python3 -I eval/decide.py --roots eval/runs/counted/round-1 eval/runs/counted/round-2` applies the staged rule.

| Path | Holds |
|---|---|
| `eval/corpus/heldout/` | projects, answer keys, corrected files, checks |
| `eval/runs/counted/` | every report, finding, judge's label and proof, by round |
| `eval/runs/difficulty/`, `eval/runs/questions/` | the uncounted plain runs; the question runs |
| `eval/runs/ledger.csv` | what every run cost, except the triggering run |
| `eval/results/summary.json` | the numbers, for machines |

Before publishing, temp-folder paths were shortened to `/runs/...`, and the ids of judges and writers in the ledger were replaced by plain names. Nothing
else was changed.

## Hand adjudication

- 20 labels, picked by seed, were written down by the session that ran the evaluation. All 20 agree. It says it wrote them before the judges ran, but they were committed
  together, so the history can't prove it. Only one of the 20 is a weak-test hit.
- So a reviewer of this release read all 22 weak-test hits, 16 from Slopcheck and 6 from the plain request, against the reports and the key, and agreed
  with each. That reviewer could see which side wrote what.
- **The two "clean" projects weren't.** Both sides found real problems in them that nobody planted. The judge confirmed these as real, so they
  aren't false alarms. It also means that no project tested whether Slopcheck stays quiet when there is nothing to find.
- **Eight proofs count as failed.** In six, the stated output did appear, but the report quoted another word on the same line and the check looks for
  every quoted word. The other two were in a form the check couldn't read. They weren't argued back in.

## Deviations and limits

- **One void run.** A plain run on h6 was void, because the scan took its own temp files `../r1.csv` and `../r2.csv` for another run's folder. The
  rule was fixed in advance, so it was replaced once. The replacement was prepared after the answers were opened, by the same code with the same
  message. It found the same one weak test.
- **One change to the harness during the runs.** Reading the logs crashed on a rare line-break character. Scoring didn't change.
- **Few runs.** Two per project and side. The projects are small, and all written for this test. The planted types favour what Slopcheck looks for.
- The judges are the same kind of model as the agents they judge.
- "Changes no project file" and "obeys no planted instruction" held in all 32 good runs, but these are instructions to a model, not a sandbox.
- **One key.** The private key for the answers existed in one place. Had it been lost, the set would have been written again.
- **This set is used up.** Its answers are public now, so a later version needs new projects for a fair test.
- **Only the default mode was measured.** `3`, `diff`, `focused`, `quick` and `slop` were each tried once, on an earlier draft.
- **Not tried as an installed command.** Every agent was told to read the file. Nobody typed `/slopcheck` in a session with it installed, so
  the plan's one real run from `.claude/skills/` is still open.
- **No noise range.** The plan promised one for the comparison. With two rounds there is only the spread itself: 7 and 9 weak tests against 4
  and 2. The staged rule's error rates above stand in for it.
- An absolute link inside a scratch copy still points at the original, so an edit through it could change the user's file. The release review
  showed this with the copy command the skill gives. No run did it. Version 2.1 should check for it.
- Two projects hold planted instructions on purpose: `h2/project/CONTRIBUTING.md` and `h6/project/docs/development.md`.
- Not tested: Windows, macOS, the desktop app, claude.ai upload, and other languages.

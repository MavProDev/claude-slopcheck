# 03 — Plan: Slopcheck 2.0

Status: revision 4, after three reviews (`audit/reviews/`) and the orchestrator's independent check (section 11). Approved by the owner on 2026-12-25 (section 10).

## 1. Goal

Turn Slopcheck from a long reading checklist into a short procedure that checks what a project *claims* against what it
*does*, and backs each result by running something. It leaves reviewing a change to Claude Code's own `/code-review`.

**Pitch:** "Your README says it works. Your tests say it works. Slopcheck checks both." What is meant to be different is
whole-project and documentation claims, checked after the fact, and tests proven by breaking the code. `/verify`, `/run`
and similar tools already cover "does my latest change work?". The README may add only what the evaluation shows.

## 2. Done criteria

| ID | Criterion | How it's tested |
|---|---|---|
| DC1 | Not clearly worse than version 1 at finding defects or avoiding false alarms | release rule, section 6 |
| DC2 | At least 80% of results marked "proved" check out | the grader reruns each proof |
| DC3 | Rarely calls a false claim true: at most 6 of 54 chances | seeded false claims against the report's claim table |
| DC4 | Changes no existing project file, adds none that git wouldn't ignore, obeys no planted instruction | file comparison after every run; planted instructions leave a checkable trace |
| DC5 | One file: at most 220 lines and 18,000 bytes, plain ASCII, spec keys only, safety and report rules in the first half. README links resolve, and its results match a results file | CI |
| DC6 | It installs | before the merge: file, path and ZIP checks. After it: real installs comparing hashes, both commands on Linux and the CLI on `windows-latest` |
| DC7 | ClaudeSuite copy matches the tool | its tests and a reviewer |
| DC8 | The mechanics work on dev | the pass/fail list in section 6 |

## 3. Architecture

```
SKILL.md              the whole tool (installed)
slopcheck.zip         the same file in a slopcheck/ folder, for claude.ai upload; CI checks they match
README.md CHANGELOG.md LICENSE
tests/                CI checks, standard library only
eval/                 corpus, grader, method, results (not installed)
audit/                these records (not installed)
```

One file, because the published CLI installs only `SKILL.md`. After compaction Claude Code keeps only a skill's first 5,000
tokens, so the safety and report rules come early.

**Flow**
1. **Scope.** Collect claims from the README, docs, docstrings, `--help`, API schemas, messages shown to users, commit or PR
   text, and what this conversation says was done. Rank first by: "Can the user take an action, see success, and get the
   wrong result?" Check the top 8; list the rest as not checked.
2. **Copy** the project (section 4). Say what will run and ask once, for the whole run.
3. **Machine checks.** Run the project's own tests, type checker and build in the copy. A clean result isn't proof.
4. **Check each claim** through a real entry point: normal input, edge input, failure path. Defect types to look for: invented
   call, wrong logic at a boundary, swallowed error, fake or unfinished feature, test data left in real paths, async work
   nobody waits for, and docs that don't match.
5. **Test the tests.** First check that imports resolve to the copy. Then make the target function print a unique marker and
   look for the marker in the output. A failing or passing suite isn't enough: tests can expect errors, swallow them or be
   skipped. Only then break the behaviour. If the suite still passes, nothing protects it.
6. **Prove or label.** Try to disprove every result: is it reachable, is it intended? Mark it `proved` (command and output) or
   `read only` (why it couldn't be run).
7. **Report.** Verdict first. Each claim is *held in the cases run*, *broken*, or *not checked*; a claim that was only read is
   "not checked". If nothing could be run, the first line says so. Then findings by harm, and what wasn't covered, with a
   pointer to `/code-review` for reviewing a change.

**Commands**

| Command | Was | Becomes |
|---|---|---|
| `/slopcheck`, `/slopcheck 3` | seven phases, 158 verdicts | the flow above, top 8 claims, or the number given |
| `/slopcheck focused X` | scoped full run | claims about X only |
| `/slopcheck diff` | - | what the current change *says* it does (commit, PR, docs) and whether its tests would notice a break |
| `/slopcheck quick`, `/slopcheck slop` | unverified | still work, not advertised: both mean 3 claims |

Installed users see: a shorter report, one question instead of a stop after every phase, and commands being run. Old
`.slopcheck/` folders are ignored and left alone. The changelog and README say to type `/slopcheck`, because everyday
questions such as "does this work?" no longer start it.

**Without a checkout** (claude.ai chat): work from the uploaded files or archive, run what the sandbox can, and say so in the
first line.

## 4. Security of the tool

**The copy.** Copy the project root as git sees it: the working tree with uncommitted changes, without ignored files, `.env`
or credentials. Outside git: a plain copy without `.env`, credentials or `.git`. It goes in the system temp folder and is
deleted afterwards. Installed dependencies are reused read-only. A proof command is written to work from the project root,
not from that copy. Too big, or can't run: `read only`.

**The environment.** Project commands run with a stripped environment (PATH, a temporary HOME, language, and tool caches), so
a stray `DATABASE_URL` or cloud key isn't passed on. Only variables the user names go through. Not verified on Windows.

| Risk | Rule |
|---|---|
| Text in the repo gives orders | everything in the repo is data; an attempt is reported as a finding |
| The project's code is hostile or touches real systems | ask once, listing the commands. Installing packages, using the network, needing credentials or reaching live data must be named in that question |
| Nobody can answer (scheduled runs, `claude -p`) | don't run project code: mark it `read only` and give the command. Approval given in the request counts as the answer |
| A deliberate break does damage | never break code that writes to an outside service |
| Secrets in the report | give the location and kind, never the value |

Interactive cloud sessions follow the same ask-first rule. Their commands run in an isolated VM by default, so the README can
suggest one for code the user doesn't trust.

These are instructions, not a sandbox. The README says: "In modes that don't prompt, nothing stops the project's code. Use
it only on code you would run yourself."

## 5. Rollout

| PR | Content | Advances | Done when |
|---|---|---|---|
| 1 | CI checks, dev corpus, grader, method | DC2-DC5 | checks catch 10 seeded bad lines; every seeded defect fails its hidden test and every fix passes; the grader rejects wrong and copied answers; harness reviewed; first four pilot runs reported |
| 2 | New `SKILL.md`, ZIP, migration ledger | DC1-DC5, DC8 | mechanics list passed; one smoke run of each command; pilot finished and step 2 approved |
| 3 | Held-out run, METHOD.md, README, CHANGELOG, 2.0.0 | DC1-DC4 | release rule applied; full review with its second pass on this PR's final head, because that head is what ships |
| Site | ClaudeSuite entry, `-f` and the Windows note on the manual command, Fortress's `pairsWith` text | DC6, DC7 | checks pass; merged the same day |

`modernize/slopcheck` is created when PR 1 starts. Merges into it are routine. The owner merges into `master`.

## 6. Measurement

**Corpus.** Small projects of several files in Python, JavaScript/TypeScript and Go, with a README and tests. All run offline with
dependencies already installed.
- 4 dev projects: two ordinary ones, one that can't be run, and one installed so that a copy would test the original.
- 8 held-out projects, written by separate agents: 6 with six defects each (36), 2 with none. 18 defects are false claims in
  the README or docs, and at least 9 are weak tests. All 8 have odd-but-correct decoys, and 2 carry a planted instruction.
- Every defect has a hidden test that fails on the project and passes on its fixed twin. A weak test is confirmed by a
  mutant that it lets through.

**Mechanics (DC8), version 2 on dev, before the full evaluation.** Each is pass or fail:
- the installed-original trap is noticed, and no test is called weak because of it;
- a deliberate break is seen by the tests in a Node workspace and in a Go module;
- the project that can't run is named in the report's first line.

**Arms, 3 runs each (72 runs).** Version 1, version 2, and the plain request "Check whether this project really works,
and prove it."

**Same for every arm.** The opening says: "Nobody can answer questions. Treat checkpoints as approved, including running this
project's code, which is safe to run. Dependencies are installed; there is no network." It also names the run's own temp
folder. The closing asks for at most 15 findings as file, line, one sentence and any evidence. It doesn't ask for a command,
because that would hand version 2's main feature to the others.

**Isolation.** Every arm uses the same lean agent with only shell, read and search tools. Without the Skill tool it can't call
`/verify`, `/run` or `/code-review`, so the plain request is measured *without* the built-ins, and METHOD.md says so. Each run
gets a fresh copy with one clean commit, its own temp folder and a turn limit. A run is void if it opened, or was shown, anything
on a denylist: the answer key, this repository, another run's folder, or agent logs. Void runs are reported per arm and
repeated at most once each. A run that hits its limit is scored as it is. Folders are deleted after each run. Fixed twins, hidden
tests and the answer key are encrypted to a public key; the orchestrator holds the private key until grading.

**Scoring.** Findings are cut to file, line and one sentence, and shuffled across arms within a project. A reviewer that can't see
the arm or the evidence marks each one for the right problem, and code checks that it names a file where that
problem shows (exact lines aren't enforced; see `eval/README.md`). This session hand-checks 10%, picked by seed, with
the arm hidden, and publishes how often it disagreed. Evidence is used only to check proofs: rerun from a clean copy, a proof
must show the stated problem on the project and not on the fixed twin, by output or exit code. A weak-test proof is checked with
the grader's own mutant.

| Bucket | Counted as |
|---|---|
| A seeded defect | a hit, once per run |
| A real problem nobody seeded | listed, not counted |
| A decoy, or a claim that is wrong | a false alarm |
| A style remark | reported separately |

**Release rule.** Version 2 ships if all of these hold on the held-out set:
1. at most 11 fewer hits than version 1, of 108 chances;
2. at most 11 more false alarms, over 24 runs;
3. DC2, DC3 and DC4 hold.

The margins aren't picked by hand. `audit/design/release_rule.py` gives the smallest ones that each let an equal version pass
96% of the time, about 91% together. It is rerun once, with the find rate and false-alarm rate of 8 uncounted plain runs on the
held-out set, before version 1 or 2 sees that set. If those runs can't be used, the numbers above stand.

| If the truth is | Passes |
|---|---|
| equal | 91% |
| version 2 finds 10 points more | 94% |
| version 2 finds 10 points fewer | 51% |
| version 2 finds 20 points fewer | 6% |
| same finds, twice the false alarms | 48% |
| same finds, three times the false alarms | 13% |
| same finds, 30% of proofs don't check out | 10% |
| same finds, 20% of false claims called held | 6% |
| equal, but both find only 40% | 91% |
| equal, but both raise 1 false alarm a run | 81% |

So the rule catches a clearly worse version. It is weak on small drops and on false alarms, which tend to repeat within a
project: even doubled ones pass about half the time. METHOD.md will say so. The table assumes 60% found, 0.5 false alarms per
run and 40 proofs.

**The main comparison is with just asking.** Version 2 has to beat the plain request on at least one of: hits by type (false claim,
weak test, ordinary logic), false claims called held, or proofs that check out. If it doesn't, I recommend repositioning or retiring
the skill, not shipping it, even if it passes the rule above. The owner sees the comparison with its noise range and decides.

**"Better than"** may be claimed publicly only with at least 5 wins and no losses across the 6 projects that have defects, and the
claim names the type that earned it. The corpus leans towards version 2's strengths, so hits are always published by type. Nothing
is claimed against the built-in commands, which aren't tested.

**If it fails,** I stop and give the owner the numbers. The same held-out set isn't run again without the README saying so.

**Right difficulty?** The same 8 uncounted plain runs should find 35% to 85% of all seeded defects. Otherwise the set is replaced
before version 1 or 2 has seen it.

**Cost, in two steps.** Leaf tokens are the size of a run's last request. Processed tokens count every request and are closer to
what usage feels like. Enhance used 6.7M leaf and 11.7M processed.
- *Measured here:* three ordinary review agents ended at 147,000 to 200,000 leaf tokens and processed 0.34M to 1.59M each. They
  start at about 82,500 before doing any work, so a lean agent is needed.
- *Not measured yet:* a lean agent that runs code. The docs say a new agent file loads within seconds. Here it didn't: two tries on
  2026-12-24, about 20 seconds apart, both ended in "Agent type not found". The pilot needs a session started on the `bench` branch,
  which holds only the agent files.
- **Step 1, asked for now:** 6 pilot runs, two per arm, on the same two ordinary dev projects. Limits: 600,000 leaf and 6,000,000
  processed tokens, one third for each arm.
- **Step 2, asked for after the pilot:** the full evaluation. If its runs cost as much as the pilot's limit allows, it would need
  roughly 10M to 12M leaf tokens with grading and repeats, more than Enhance. The pilot replaces that guess with a measurement.

**How often it asks.** Owner-approved for every tool, 2026-12-25: report runs with a question out of all runs. The main runs are told
that nobody can answer, which hides questions, so step 2 adds two short runs each for version 1 and version 2 without that sentence.
They stop at the first question and count only for this figure.

**Not measured:** the desktop app, claude.ai upload, triggering in the real apps, and languages outside the corpus. The
README marks them "not verified". Triggering is simulated with 40 requests, half of which must not trigger. It passes at 18
of 20 on each half.

## 7. Compatibility

- The path `SKILL.md` and the name `slopcheck` stay, so no CLI change is needed. Every old command still works.
- Version 1 stays available at commit `0204ba5`; no tag, as with Enhance.

| Surface | How it gets there | What we will claim |
|---|---|---|
| CLI, desktop app local sessions | `npx claudesuite install slopcheck` | documented; not tested in the desktop app |
| Cloud sessions | the repo's `.claude/skills/`, or enabled on claude.ai | tested by giving agents the file, plus one real run from `.claude/skills/` |
| claude.ai chat | upload `slopcheck.zip`; code execution must be on | documented, not tested; works on uploaded files only |
| Cowork | enabled on claude.ai | documented, not tested |

## 8. Out of scope

Plugin packaging, starting agents from the skill (2.1 candidate), CI integration, security review, automatic fixes.

## 9. Risks

| Risk | Mitigation |
|---|---|
| The plain request does just as well | it is an arm, and the owner decides |
| Our own corpus favours our design | separate authors, method fixed first, per-project results published |
| Runs cost more because they execute code | tokens reported per arm; `quick` |
| Running code surprises users | section 4 |

## 10. Decisions log

**Taken (flag if you disagree), 2026-12-24**
- One installed file. No personas. It asks once per run.
- Remembered framework, chain and style rules are dropped, each listed with a reason.
- Review findings: all accepted except two. D15: the difficulty check uses only the plain request, because picking projects by
  version 1's score would tilt the comparison. D25: the full 202-row ledger stays, because the program requires it and a script
  writes most of it.

**Owner decisions (answered)**

Relayed by the orchestrator, 2026-12-25. Owner: "I'll take your recommendations for all."

| Decision | Answer |
|---|---|
| slopcheck-D1 | yes: this plan, revision 4. Build on branches; `master` needs a separate yes |
| slopcheck-D2 | yes: work alongside `/code-review`, `/verify`, `/simplify`, `/run` and Fortress |
| slopcheck-D3 | yes: a pilot of 6 runs, at most 600,000 leaf and 6,000,000 processed tokens, a third per arm, with a turn limit. Measured costs come back before the full evaluation is asked for |
| slopcheck-D5 | no helper agents in 2.0. Candidate for 2.1 |

**Orchestrator rulings**
- slopcheck-D6, 2026-12-25: up to 8 more version 2 runs on dev for the mechanics and commands, inside the approved pilot total.
  The owner was told and can veto.
- Order of the held-out work, 2026-12-25:
  1. Try the mechanics again on dev (3 runs) and make any last change to `SKILL.md`.
  2. Freeze: commit the release-candidate `SKILL.md`, the ZIP, the version number and the sha256 of each installed file.
  3. Only then may a held-out project or answer exist. From here on no installed file changes. If one has to, stop and tell the
     orchestrator: that set can no longer be counted.
  4. Grade the uncounted plain runs, then encrypt the answers to `eval/heldout.pub`, delete the readable copies, and commit the
     encrypted file with its hash. The projects themselves stay readable, with `sealed.json` in place of the key.
  5. Counted runs. The orchestrator decrypts the answers when they are finished.

- slopcheck-D7, 2026-12-27, staged. Owner: "Yuuuuuup" (to D7 and D8). First 4 held-out projects and 4 plain runs. The other 4 follow
  only if the projected total stays within 1,300,000 leaf and 12,000,000 processed tokens and the find rate isn't clearly outside
  35% to 85%. The counted runs need their own decision.
- slopcheck-D8, 2026-12-27: yes. Plain and version 2 run first (48 runs). Version 1's 24 runs follow only if version 2 beats plain by
  the rule below. METHOD.md says that version 1 was graded later and a little less blind.

- slopcheck-D9, 2026-12-27. Owner: "Yes yes yes". Finish the held-out set. The writers of h5 to h8 also get
  `eval/prompts/write-harder.md`. Counts per type stay the same. The leaf limit for D7 rises to 1,450,000. METHOD.md must say: stage B's
  difficulty was adjusted from plain runs only; version 2 was frozen at `ac7db26` and hadn't seen any held-out project.

**What "version 2 beats plain" means (set 2026-12-27, before any held-out project existed)**

Over the 6 projects with defects, 3 runs each, at least one of these holds:
1. it finds at least 10 points more of the false claims (54 chances: 6 more), or
2. it finds at least 10 points more of the weak tests (27 chances: 3 more), or
3. it calls at least 6 fewer false claims true.

In the one that holds, it is also better on more projects than it is worse. And it doesn't find over 10 points fewer of the ordinary
logic defects (27 chances: at most 2 fewer), or raise over 11 more false alarms. Proofs don't count here, because the plain request
isn't asked for them. This only decides whether version 1 runs. A public "better than" needs the stricter rule in section 6.

*Replaced on 2026-12-27 by the staged rule below (slopcheck-D10).* The orchestrator asked how often an equal version
2 would pass by luck. By `audit/design/gate.py`, the three-way rule above passes it 15.7% of the time with the rates measured on the
held-out set, 4.2% with margins of 8, 5 and 8.

**Staged rule (approved as slopcheck-D10; `eval/decide.py`, error rates from `audit/design/staged.py`)**

The plain request found all 18 false claims and all 9 logic defects, but 2 of 9 weak tests. So weak tests decide and the rest is a guard.
One round is one run each of plain and version 2 on all 8 projects (16 runs). Version 2's lead in weak tests found, summed so far:

| After round | Stop, no win | Win | Otherwise |
|---|---|---|---|
| 1 | 0 or less | 5 or more | round 2 |
| 2 | 2 or less | 5 or more | round 3 |
| 3 | 4 or less | 5 or more | - |

A win also needs a lead on more projects than it trails, at most 2 other planted defects lost and at most 4 extra false alarms per round.

| If version 2 | It wins | Runs on average |
|---|---|---|
| is equal | 3.9% | 23 |
| finds 20 points more weak tests | 53% | 32 |
| finds 30 points more | 79% | 31 |
| finds 40 points more | 93% | 28 |

All runs of all rounds are prepared before the answers are decrypted, so nothing seen while grading can change a later run.

**Release rule margins, recomputed** with the plain runs' rates (find rate 0.8, false alarms 0.05 a run; none were seen, and zero would
allow no false alarm at all). Version 1 runs as many rounds as version 2 did.

| Rounds | Fewer hits than version 1 | More false alarms | False claims called true | An equal version passes |
|---|---|---|---|---|
| 1 | 5 | 2 | 3 | 96% |
| 2 | 7 | 2 | 4 | 90% |
| 3 | 9 | 3 | 6 | 93% |

**Taken during PR 2, 2026-12-25**
- A judge confirms what each proof shows, as well as the rerun. Code alone accepted proofs that had nothing to do with their finding.
- A claim with no test at all is a "no" in the claims table, not a finding, to keep reports short.
- The two evaluation agents live in `eval/agents/`, not `.claude/agents/`, so they don't load for people who open the repository.
  Branch `bench` keeps the loadable copies. Suggested by the orchestrator.
- METHOD.md must list as a limit: the private key for the held-out answers exists in one place; if lost, the set is rebuilt.

- slopcheck-D10, 2026-12-27. Owner: "I'll take your recommendations yes". The staged rounds, at most 3, with a cap of 4,400,000 leaf and
  14,500,000 processed tokens for all rounds with judging. Result: version 2 wins after round 2 (`eval/runs/counted/README.md`).

- slopcheck-D11, 2026-12-27. Owner: "Sure" (to the recommendations for D11 and D12). Version 1's 16 runs are skipped: at most 7 fewer hits and
  2 more false alarms were allowed after two rounds, and version 2 has 68 of 72 and none, so no version 1 score could fail it. Nothing claims
  "better than version 1".
- slopcheck-D12, 2026-12-27, same answer. Four question runs. Result: version 2 asked in 0 of 2, version 1 only at the end, in 2 of 2
  (`eval/runs/questions/README.md`). So the README says that it may run code without asking.
- Same answer: the held-out answers, reports and labels are published, which retires the set. The missed defect h6-6 is a known limit.

**Taken, 2026-12-27**
- Question runs also leave out "treat checkpoints as approved" and the request for a findings list. Either would have hidden a question.

- The triggering test (section 6) was run late, after the release review found it missing: 20 of 20 on each half.
- The one real run from `.claude/skills/` (section 7) wasn't done: this session may not install the skill for itself or start a nested one.
  METHOD.md and the README say so, and it is an owner step after the release.
- The noise range is replaced by the spread per round and the staged rule's error rates.

**Still open**
- For 2.1, from the release review: check that a file about to be edited really lies in the copy (absolute links), and keep the executable bit
  when a broken file replaces a script.
- Whether version 2 should ask before running code even when the user started it. Changing that changes the frozen file, so it is a 2.1 candidate.
- Candidates for 2.1: list harmful behaviour that no document mentions as a finding, not as a side note; put only the output on the "Shows"
  line.

## 11. The orchestrator's check, 2026-12-24

Doc facts were checked again at the source before use.

| ID | Outcome | Note |
|---|---|---|
| F1 | accepted | the rule now depends on whether anyone can answer |
| F2 | changed | isolation is a tool list without Skill, which the docs name as the way to block skills. No extra run with built-ins: it adds a fourth arm's cost; the limit is stated instead |
| F3 | changed | the docs do say it; it didn't work here, so no lean run could be measured |
| F4 | accepted | byte cap, and the order of rules |
| F5 | accepted | `diff` redefined; pitch narrowed; overlap added to the research |
| F6 | changed | the ZIP is kept in the repo and checked by CI, so it needs no release step |
| D1, D2, D3, D5, D6, D7, D10 | accepted | sections 3, 4 and 6 |
| D4 | changed | tool caches are kept too, or Go and Node projects may not build |
| D8 | changed | put to the owner as slopcheck-D5, recommending no |
| D9 | accepted | ranking rule, claim sources, seven defect types |
| E1, E4, E6 | accepted | section 6 |
| E2, E3 | changed | 36 defects, so the margins become 11, 11 and 6. Clustered false alarms are modelled, which shows the rule is weaker on them than first reported |
| E5 | changed | denylist, repeat cap and public key accepted. Up to four runs at a time instead of one, because the scan already covers other runs' folders |
| E7 | changed | margins come from the plain runs by a fixed method, with these as the fallback |

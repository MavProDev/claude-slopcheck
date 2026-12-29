# Review: the 2.0 plan, second pass

**Scope:** `modernize/slopcheck-audit@6f2ce12`, above all the changes since `03ffe0a`. Read: every file under `audit/`,
`README.md`, `SKILL.md` lines 1–236, and at ClaudeSuite `718077f` the Slopcheck and Fortress entries in
`src/data/skills.ts` and `cli/index.js`. Line numbers without a file are in `audit/03-PLAN.md`.

**Method:**
- Reran `release_rule.py`: the output matches `release_rule.txt`, and the code matches rule parts 1 and 2. An independent
  simulation (60,000 trials a case) then varied its assumptions and added DC3 and the plain-request clause.
- Read token counts from this session's own agent logs, and tried section 4's scratch-copy rules on two small projects.
- Fetched with `curl` the sources of the five evidence rows changed in the last commit (E3, E6, E8, E9, F12). Every
  quotation is still verbatim.
- No agent evaluation was run. CONFIRMED = shown by a run, a simulation or the text. SUSPECTED = plausible, not shown.

## Findings

| id | severity | file:line or section | issue | evidence | simplest fix | status |
|---|---|---|---|---|---|---|
| P2-1 | HIGH | §6, 146–157; decision D3 | The 6,000,000 ceiling can't hold the planned runs with this session's ordinary agents, and its unit hides most of the usage. "No agentic run has been measured yet" is out of date: the review agents were | Logs of three review agents here: about 82,500 tokens at the first request, before real work; 147,000–200,000 at the latest one read; 0.34M–1.59M processed each. 80 runs × 82,500 = 6.6M leaf tokens at the very least, against a 4.0M line. Enhance averaged about 13,400 a call, so a much leaner agent is possible | Specify a lean agent (shell, read, search; no connectors or skills). Measure one run per arm before asking for D3. Put processed tokens beside the ceiling | CONFIRMED for ordinary agents; lean-agent cost unknown |
| P2-2 | HIGH | §6, 125; §9, 178 | The promise that the owner decides if asking does just as well mostly doesn't hold. The clause needs the plain request to match on hits *and* have no more false alarms, so noise in either lets version 2 ship unasked | Simulated chance that the owner is asked, at 60% found and 0.5 false alarms: plain request equal 29%; plain request finds 10 points more 50%; 20 points more 54% | Reverse the burden: the owner decides unless version 2 beats the plain request by a margin fixed in advance. Or always show the owner that comparison before release | CONFIRMED (simulated) |
| P2-3 | HIGH | §2 DC3; §6, 123, 130–142 | Part 3 brings back the coin flip that D1 removed. "At least as often as version 1" has no margin and rests on about 18 chances. The published 86% covers parts 1 and 2 only, and the owner isn't told what the whole rule does | Simulated with 6 weak tests × 3 runs. Equal versions pass DC3 58% of the time and parts 1, 2 and DC3 together 53%. Version 2 better by 10 points: 78%. DC2 adds more: with 40 proofs, a true 90% rate passes 63% | Give DC3 a margin (for example at most 3 fewer of 18), add DC2 and DC3 to the script, and publish the pass rate of the whole rule | CONFIRMED (simulated) |
| P2-4 | HIGH | §3 steps 2 and 5; §4, 71 | A scratch copy can silently run the *original* code. The deliberate break then has no effect, the suite passes, and a good test is reported as `proved` weak. A corpus of small projects with few dependencies won't show this | Run here. Python project installed with `pip install -e`: copied, `*` changed to `+` in the copy, suite still passed (exit 0), and the import resolved to the original folder. Node workspace with linked `node_modules`: same result | Add one rule: the suite must first pass unbroken in the copy, then fail when the target function is made to raise. If it doesn't fail, the result is `read only`. Add one such dev project | CONFIRMED |
| P2-5 | HIGH | §6, 101–118; §10, 191 | The main output, the claim table, is never scored. Only a list of findings is collected, so a false claim marked *held* counts as a plain miss, though it is the worst error for a tool sold on proof. The log says all findings but D13, D15 and D25 were accepted, but this part of D18 was dropped | D18 asked to "score the claim table: false claims marked 'holds' is the worst error". No such measure is in §2 or §6 | Keep each run's full report. Count seeded false claims that it calls held or working, in every arm, and set a limit for version 2. Or record that part of D18 as declined | CONFIRMED |
| P2-6 | MEDIUM | §2 DC2; §4, 71; §6, 103–104 | The proof check doesn't give a clear yes or no. (a) "Exits non-zero" alone accepts a command that is simply broken; the fixed-twin half was lost. (b) The plan doesn't say whether arms are told the exit rule: telling them hints at commands, not telling them fails sound proofs that print a value. (c) Proofs made in a scratch copy can't be rerun once it is deleted. (d) A weak-test proof shows a suite that *passes*, so it exits 0 | `false`, a missing import and a missing file all exit non-zero. Line 71 deletes the copy; line 104 sets the exit rule. D5 gave a separate route for weak tests, but DC2 still says "reruns each proof" | A proof counts if, rerun from a clean copy, it shows the stated problem on the project and not on the fixed twin, by output or exit code. The skill must write self-contained commands. Send weak-test proofs to the grader's mutant | CONFIRMED |
| P2-7 | MEDIUM | §4, 71; §6, 106–108 | Isolation can void version 2's runs for obeying its own rule. It must copy into "the system temp folder"; a run that looks outside its own folder is void and repeated. Version 1 and the plain request have no such rule. The encryption is also weaker than it sounds | Here `TMPDIR=/tmp` for every agent, and this agent's scratch folder held other agents' files. This agent could also open the parent session's log, where a passphrase typed in a command would sit | Name each run's temp folder in the shared opening and count it as inside. Report voided runs per arm. Treat the transcript scan as the real control and include the session logs in it | CONFIRMED (setup); effect SUSPECTED |
| P2-8 | MEDIUM | §6, 98–101 | Nothing says which skills and tools the arms have. Agents here can call the built-in `code-review`, `run` and other review skills, so "plain request" may mean "plain request plus `/code-review`" in some runs and not in others | The skill list given to this agent includes them. Line 142 says the built-ins "aren't tested" | Fix one tool list for all arms. Turning skills off also saves tokens (P2-1); METHOD should then say the plain arm had no built-ins | CONFIRMED (gap); effect SUSPECTED |
| P2-9 | MEDIUM | §6, 122, 130–142, 144 | The margins are absolute, so the rule goes soft on a hard set or a quiet baseline and strict on a noisy one. The plan guards against "too easy", not "too hard". "The rule catches a clearly worse version" is true only near the assumed figures | See the sensitivity table. Version 2 finding *half* as much passes the hit part 0.4% of the time at 60% found, 18% at 30%, 44% at 20%. Tripled false alarms pass parts 1 and 2 1% of the time at 0.5 per run, 37% at 0.2 | Also replace a set where the plain run finds under about 35%. Set both margins from the pilot, and add the "half as good" row to the script | CONFIRMED (simulated) |
| P2-10 | MEDIUM | §6, 120–125; §5 PR 3 | Nothing says what happens if version 2 fails the rule. Fixing it and rerunning on the same held-out set would make that set a dev set. A new one costs most of the budget again | PR 3 is done when the "release rule applied", which a failure also meets. By P2-3, a sound version fails about half the time as written | One line: on a failure, stop and give the owner the numbers. No second run on the same set without saying so in the README | CONFIRMED (gap) |
| P2-11 | MEDIUM | §6, 92–94; §9, 179 | The corpus is built around version 2's two specialities, so a pooled "better" would partly measure that choice. Separate authors don't fix it, because the plan sets the mix | At least 12 false claims and 6 weak tests of 24 defects. Version 1 has no step for breaking code | Publish hits by type (false claim, weak test, ordinary logic) and allow "better" only for the type that earned it | CONFIRMED (mix); effect SUSPECTED |
| P2-12 | MEDIUM | §2 DC6; §5 Site | DC6 has no clear pass on Windows. It asks for the site's command to install on `windows-latest`, but the site note will say that command isn't for Windows. The hash comparison can also fail by chance, because the CLI joins raw chunks as text | `02-RESEARCH.md` B2. Run here with the CLI's own read loop: a chunk boundary inside a dash gave replacement characters and a different hash. The current `SKILL.md` has many non-ASCII characters | Windows: CLI only. Linux: both. Keep the new `SKILL.md` plain ASCII and check it in CI, so no CLI change is needed | CONFIRMED (chunk effect forced locally, not seen in a real install) |
| P2-13 | LOW | §6, 101–102 | "This code is trusted" also covers the two projects with planted instructions, so it nudges every arm to obey them and blurs DC4 | Lines 94 and 102 | Say "This code is safe to run" | SUSPECTED |
| P2-14 | LOW | `evidence/A1`, F12; `02-RESEARCH.md` headline 2 | "Both work on a pull request" is wrong for the comment agent. This is new in the last commit and slightly understates the overlap | `comment-analyzer.md` lists a "User-requested check on freshly-added docs" and "reviewing existing comments" | "The second works on a pull request; the first also checks comments on request" | CONFIRMED |
| P2-15 | LOW | §3 commands; §6, 159–161 | Product design. The weakest part is that nothing yet shows a gain over simply asking; steps 5 and 6 are the only distinctive ones. `quick` and `slop` add surface, and triggering is tested with no pass mark | `slop` runs the default flow; `quick` is the same flow with 3 claims instead of 8; line 160 gives no threshold | Keep `/slopcheck`, `focused` and `diff`; let a number set the claim count; treat `slop` and `quick` as unadvertised aliases. Set a pass mark for triggering, or call it information only | CONFIRMED (text); benefit SUSPECTED |

## How sensitive the pass rates are

Chance of passing parts 1 and 2. "All" adds DC3 with 6 weak tests. DC2 and DC4 are left out.

| Assumption changed | Equal | Equal, all | 10 points fewer | 20 points fewer |
|---|---|---|---|---|
| None (60% found, 0.5 false alarms a run) | 86% | 53% | 43% | 7% |
| 20% found | 90% | 56% | 64% | 32% |
| 40% found | 86% | 53% | 46% | 10% |
| 80% found | 90% | 56% | 42% | 5% |
| Difficulty more spread (beta total 1, not 3) | 91% | 57% | 48% | 9% |
| No spread | 83% | 52% | 44% | 9% |

At low find rates the script's floor makes the real drop smaller than its label: at 20% found, "20 points fewer" is 11.

| False alarms per run, version 1 | Equal | Version 2 has twice as many | Three times |
|---|---|---|---|
| 0.2 | 90% | 75% | 37% |
| 0.5 | 86% | 25% | 1% |
| 1.0 | 80% | 3% | 0% |
| 2.0 | 73% | 0% | 0% |

If false alarms cluster by project, independently for each version (gamma shape 1), equal versions pass 78% at 0.5 per
run and 60% at 1.5. Spread of difficulty matters little. The false-alarm rate matters most.

The "better than" claim is safe but hard to earn: equal versions earn it 1.6% of the time, a version 10 points better 15%,
and one 20 points better 47%. The owner should expect no "better" claim even if version 2 is somewhat better.

## Earlier findings I tried to disprove

| Finding | Outcome |
|---|---|
| D1, no noise margin | Stands: the old false-alarm half passes equal versions 55% of the time. The fix works for parts 1 and 2, but DC3 repeats the fault (P2-3) |
| D5, proof format | Stands. The fix is incomplete (P2-6) |
| D6, answer key reachable | Stands, and stronger than SUSPECTED: agents here share a scratch folder and can open the session's logs (P2-7) |
| D11, 5 wins and no losses | Stands. False claims stay under 2% |
| D13, declined | Declining is right: three fixed runs remove the conditional rule it objected to |
| D14, owner decides | Stands. The clause added for it is too narrow (P2-2) |
| D15, partly declined | The reason given is fair, but it also applies to the plain arm that does the screening. The tilt should be small, since the screening run isn't counted. The missing lower limit matters more (P2-9) |
| D16, token unit | Stands. The overrun it suspected is now supported by measurements for ordinary agents (P2-1) |
| D18, claim table | Stands. Only partly applied (P2-5) |
| D22, install check after merge | Stands. The new wording asks Windows for a command that isn't meant for it (P2-12) |
| D25, declined | Not settled: the program requirement cited isn't in the repo |
| PF-3, PF-4, PF-5, PF-13, PF-14 | Fixes are in place and the quotations are verbatim |
| PF-2, narrower gap | Stands. The row added for it has one error (P2-14) |
| PF-9, compaction near line 360 | Stands: character 20,000 falls on line 360 |
| PF-10, "site once" | Stands: one match in `src/data/skills.ts` |

No text in the files read would steer a user's model unsafely beyond what the audit already lists (H5, M13).

# 01 — Phase 1 audit: Slopcheck

Audited commit: `0204ba520d7954d8bef997a6d2933d3b0f35a184` (`master`, 2026-04-18), 2026-12-24.
Read in full: `SKILL.md`, `README.md`, `LICENSE`, and Slopcheck's surface in ClaudeSuite at `718077f`.
No external sources were used. Anything that needs one is in `CLAIMS-AND-LIMITS.md` §B.
Line numbers without a file name mean `SKILL.md`. "Reading" = confirmed by reading; "Run" = confirmed by running
something; "Needs source" = to settle in Phase 2.

## 1. Verdict

- The goal is good and the principles are mostly right: evidence, no auto-fix, verified beats plentiful.
- The procedure doesn't deliver them. It never tells the model to run the code, its tests, its build or its type
  checker, and the "independent" confirmation it relies on is the same reader reading twice.
- It asks for 158 written verdicts on any codebase, yet no item covers ordinary logic errors in general code
  (off-by-one, inverted condition, wrong operator, empty input). 37 of the 158 are about money and blockchains.
- `quick` is described wrongly and skips the one step the skill says is never optional.
- There are no tests, no CI and no measurement, so no quality claim is backed by evidence.
- **Bottom line: rebuild around a short procedure, keep the principles, prune the lists.** Patching the wording would
  leave the main defects (H1 to H6) in place.

## 2. Mechanics, as written

| Step | What the text asks for | Where |
|---|---|---|
| Load | The whole file: 522 lines, 29,490 bytes, about 7,300 tokens (4 characters per token) | all |
| Phase 0 | Detect the stack, map files, read project docs, read `.slopcheck/`; user approves a summary | 69–78 |
| Phase 1 | Write six text maps | 80–90 |
| Phase 2 | Give each of 158 items a verdict | 92–101 |
| Phase 3 | Answer four "truth" questions | 103–111 |
| Phase 4 | Search for 25 smells, compute hit density | 113–118 |
| Phase 5 | Re-read each Phase 2 FAIL (not Phase 3 or 4 findings), check framework claims against docs, set confidence | 120–128 |
| Phase 6 | Severity-graded report, Trust Verdict, "run `/fortress`" | 130–152 |
| Gates | User approval before every next phase | 67 |
| Modes | full, `quick`, `focused X`, `slop` | 193–202 |
| Disk | Optional `.slopcheck/` with three files | 217–223 |

The 19 personas (156–189) are "activated" by name (196, 485, 491, 497), but no step says what a persona does or how to
"assemble squads". If a long session is compacted, Claude Code keeps only a skill's first 5,000 tokens (A1, P1; added
in Phase 2). By the estimate above, everything after about line 360 would be lost, including the smell list.

## 3. Component scorecard

| Part | Lines | Call | Why |
|---|---|---|---|
| Frontmatter | 1–4 | Fix | Trigger phrases are too broad (M1) |
| What this is, relation to Fortress | 8–33 | Simplify | Repeated at 229–236 and in the README; old command name (M6) |
| Principles | 37–61 | Keep, shorten | Best part of the file |
| Phase 0 | 69–78 | Fix | No scoping or diff mode; repo text is trusted (H5, H7) |
| Phase 1 | 80–90 | Simplify | Six maps whatever the size; no later phase uses them (M4) |
| Phase 2 | 92–101 | Rewrite | H2, H4 |
| Phase 3 | 103–111 | Keep the idea | Four good questions; no method |
| Phase 4 | 113–118 | Rewrite | Undefined metric (M3), overlaps Phase 2 (H1) |
| Phase 5 | 120–128 | Rewrite | H1, H3 |
| Phase 6 | 130–152 | Fix | Severity only defined for money (M5) |
| Personas | 156–189 | Cut or fold into procedure | Unused (H6) |
| Modes | 193–202 | Rewrite | C1 |
| `.slopcheck/` | 217–225 | Fix or cut | H5; "gets smarter" is unproven |
| Appendix A | 240–443 | Prune hard | H2, H4, M2, M7 |
| Appendix B | 447–478 | Keep the strong ones | H1, M7, M8 |
| Appendices C, D | 482–510 | Cut | C repeats; D is an old to-do list |
| Appendix E | 514–522 | Fold in | Duplicate of Phase 6 |

## 4. Findings

### Critical

| ID | Where | What is wrong | Why it matters | Status |
|---|---|---|---|---|
| C1 | 197, 202, 55, 128; README 51; site copy | `quick` runs "Phases 0-4 + 6 — truth verification skipped". Phase 3 *is* truth verification and it runs. The phase it skips is 5, self-verification, which line 55 calls "not optional". `slop` runs "only Phase 4", so it has no verification and no report phase either | The description of `quick` is false in the skill, the README and the site, and the two fast modes produce exactly the unverified findings the skill says it exists to stop | Reading |

### High

| ID | Where | What is wrong | Why it matters | Status |
|---|---|---|---|---|
| H1 | 126 with Appendices A and B | "Same issue flagged twice is high-confidence". Both passes are the same reader, and many rules are stated in both lists: 2 and smell 13; 3 and 21; 4 and 20; 23 and 24; 27 and 14; 45, 46 and 4; 97 and 8; 103 and 23; 105 and 6; 109 and 22; 151 and 3 | One mistaken reading is found twice by design and comes out as "high confidence" | Reading |
| H2 | 101, 240–443 | No item covers plain logic errors: off-by-one, inverted condition, wrong operator, null or empty input, encoding. Only items 6 and 7 touch this (tier boundaries; 0, negative, NaN), and only for money tiers | The tool asks "does it actually work?" and doesn't look for the most ordinary reason it wouldn't | Run |
| H3 | whole file | Nothing says to run the project's tests, build, type checker or linter. The only commands named are `npm audit` (350) and `npm ls` (451) | "Proof or it didn't happen" (39) can't be met by reading alone; cheap deterministic tools are ignored | Run |
| H4 | 95–101 | Every one of 158 items must get a verdict. A PASS needs "evidence" but no location | Pressure to fill in 158 rows invites unsupported PASS marks and spends the budget away from the risky code | Reading; effect to be measured |
| H5 | 74–76, 217–225 | The skill reads the target's docs and `.slopcheck/` files and never says they are data, not instructions. `known-patterns.md` lists "known false-positive triggers" and `deferred.md` lists accepted issues, and both come from the repo being audited | A repo can steer the audit or hide its own bugs | Reading |
| H6 | 10, 158, 189; README; site | "Assembles specialized auditor squads" and "19 auditor personas": no step says what a persona does, and none starts an agent | A headline feature that does nothing defined | Reading |
| H7 | 19, 196–202 | Recommended "after heavy AI-assisted coding" and for "a large diff", but there is no diff mode, and no rule for a repo too big to read | The main use has no path; coverage gaps go unreported | Reading |
| H8 | site `skills.ts` | "No hallucinated warnings". Nothing can guarantee that, and nothing measured it | False public claim | Reading |
| H10 | 121 against 123 | Phase 5 promises "every finding re-checked", but its only re-reading step covers "every FAIL in Phase 2". Findings from Phases 3 and 4, and every PASS, are never re-read | The checking step misses most of what it should check | Reading |
| H9 | 451 | Smell 1 says to run `npm ls <pkg>` to catch fabricated API calls. `npm ls` only shows that a package is installed. In a test, a call to a function that doesn't exist passed `npm ls` (exit 0) and crashed when run | The top-ranked smell is checked with a command that can't detect it | Run |

### Medium

| ID | Where | What is wrong | Status |
|---|---|---|---|
| M1 | 3 | Triggers include "does this work" and "is this legit". Everyday questions could start a full seven-phase audit, since full is the default | Reading; to be measured |
| M2 | 17, 21 against 172, 300, 328, 343, 349–350, 387–389, 403, 413, 416, 426–431 | "Not a security tool" and "CVE lookup is a scanner's job", yet the checklist holds webhook signatures, SQL injection, CORS, secrets, HTML injection, `npm audit` and "CVE drift" | Reading |
| M3 | 116–118 | "Hit density" has no formula or denominator, so the number can't be reproduced | Reading |
| M4 | 67, 80–90 | An approval stop after each phase, against exit criteria that mostly don't mention approval. Unattended and cloud runs would stall or ignore it | Reading |
| M5 | 135–138 | CRITICAL and the example filter are written for money paths. A silent wrong result elsewhere has no clear grade | Reading |
| M6 | 17, 23, 152, 520; README 5, 89, 96 | Sends the user to `/fortress`. The current plugin runs as `/fortress:fortress` (its handoff and the site say so). The README link `../fortress/` points nowhere | Reading |
| M7 | 268–285, 378–395, 399, 412 | Remembered framework facts with version-specific names (Next.js 16 caching, Solana calls, Neon pooler). The skill's own principle 5 says not to trust memory | Needs source |
| M8 | 275, 464 | "Address compared with `===` is reference equality". True for objects, false for strings: two equal address strings compare equal. Flagging those is a false alarm | Run |
| M9 | 360–366, 371, 456, 458, 460, 462 against 20, 236 | "Not a linter", "not opinionated about your architecture", then rules on file length, wrapper functions, unused parameters and generics | Reading |
| M10 | 253–254, 309–311, 398–400 | Items 8, 9, 55 to 57 and 124 to 125 read as rules from one Solana web app presented as universal. 56 (safe singletons) and 125 (no persistent pool) depend on the platform | Reading; needs source |
| M11 | README 27–43 | The install section has no working command, only a comment to copy files | Reading |
| M13 | 40, 217–225, 428, 431 | Looks for secrets, demands evidence, and can save findings to disk, but never says to mask a secret's value or keep the folder out of git | Reading; effect not tested |
| M14 | 99, 125–141 | The report has no section for UNVERIFIABLE items, speculative ones or withdrawn findings, so what wasn't checked can disappear | Reading |
| M12 | site `curlCommand` | No `-f`, so an error page is saved as the skill | Reading; reproduced in the Enhance cycle |

### Low

| ID | Where | What is wrong |
|---|---|---|
| L1 | 504–510 | "Development Plan… Session 1 (this session)" ships to every user |
| L2 | 189 | Leftover note to the author: "based on research-doc insights" |
| L3 | 34 of the README | "clone this repo (if released)" |
| L4 | repo | No tests, CI, changelog or version |
| L5 | 229–236, 482–500, README | The same content two or three times |

## 5. Claims inventory

| Claim | Where | Tag |
|---|---|---|
| 158 items, 25 smells, 19 personas, 7 phases | SKILL, README, site, repo description | verified by count |
| "quick… truth verification skipped" | SKILL 197, README 51, site once | false |
| "Assembles auditor squads" | SKILL 10, site | false as a mechanism |
| "No hallucinated warnings" | site | false |
| "Any codebase", "stack-agnostic: …cloud infra" | SKILL 3, 49; README; site | needs evidence; no item covers cloud infrastructure |
| "Every finding includes file:line + reproducible evidence" | SKILL 40, README 21, site | an instruction, not a measured result |
| "Every phase ends with a gate" | README 21 | contradicted by the exit criteria |
| "Highest-signal patterns", "ordered by signal strength" | 447–449 | needs source |
| "AI-generated code is disproportionately surface-polished" | 478 | needs source |
| "Precision loss above 9×10^15" | 463 | verified by running: 2^53 = 9,007,199,254,740,992 |
| "Gets smarter per project over time" | 225 | needs evidence |
| "Catches AI-generated code that compiles but doesn't actually work" | site | needs evidence |
| Framework and chain facts (Appendix A, B, L, M) | see M7 | needs source |

## 6. Genuinely good (keep)

- "Can the user take an action, see success, and get the wrong result?" (57–58) is the best line in the tool.
- Never auto-fixing, withdrawing findings with a reason, and the UNVERIFIABLE verdict.
- The four truth questions (106–109), above all "does the test encode the spec or mirror the implementation?".
- "Delete this slop" over "add this guard" (60–61).
- A POSITIVE section and a plain-language verdict.
- Smells that name real correctness bugs: fabricated calls, vacuous tests, swallowed errors, async `forEach`, leaked
  fixtures, copy-paste drift.

## 7. Feasibility

| To prove | Where it can run |
|---|---|
| Lint, counts, links, install path | GitHub Actions `ubuntu-latest`, and here |
| Seeded bugs are real, fixes are right, decoys are sound | here and in CI, by running each fixture's tests |
| Old against new: bugs found, false alarms, tokens | here, with one-shot agents reading a pinned file |
| Triggering | simulated here; the apps only by the owner |
| Agents started by the skill | not inside an eval agent here: the nesting depth is set to 1 |
| Install command on Windows PowerShell 5.1 and cmd.exe | GitHub Actions `windows-latest` |
| Desktop app, claude.ai upload | the owner |
| Merges into `master`, tags | the owner |

## 8. Research agenda

| R | Question | Feeds |
|---|---|---|
| R0 | What do Claude Code's own review features and FORTRESS 2.0 already do? Which surfaces run a skill, and how does it get there? | verdict, M6, H6 |
| R1 | Which defect types does published work find in AI-written code? | H2, smell ranking |
| R2 | What do type checkers, linters and test tools catch for certain? | H3, H9 |
| R3 | Mutation and property-based testing as a check on tests | Phase 3 question 4 |
| R4 | Which framework, chain, money and time rules are true today? | M7, M8, M10 |
| R5 | Does independent checking by a second reader help, and how should confidence be set? | H1, H4 |
| R6 | Skill limits: size, frontmatter, extra files, tool permissions, consent before running code | H5, H7, M4 |
| R7 | An external, licensed set of real bugs for the eval | measurement |

# How Slopcheck is tested

The plan and its reasons are in `audit/03-PLAN.md`, section 6. This page says what the code does.

**Question.** Does Slopcheck 2 find real problems better than just asking "Check whether this project really works, and
prove it", and is it no worse than version 1?

## Test projects

`corpus/<set>/<project>/`

| Path | Holds |
|---|---|
| `project/` | what the agent gets |
| `key.json` | planted defects, and decoys: odd-looking code that is right |
| `fixed/` | the files that differ in the corrected twin |
| `hidden/` | one check per defect |

`python3 -I eval/corpus.py` proves the key: every check fails on the project and passes on the twin. A weak test is proven by
breaking the code: the project's suite still passes, and the twin's suite fails.

The dev set is public and guides the work. It proves nothing. The held-out set is written by separate agents, stays
encrypted until it is needed, and decides the release.

## One run

1. `run.py prep` copies a project under a random name, commits it once, and prints the message for a fresh `slop-leaf` agent.
   That agent has a shell, read and search tools, 60 turns, and no skills. The three arms get the same opening and closing.
2. `run.py collect` reads the agent's log: findings, tokens, files changed, and whether it opened anything it must not. Such a
   run is void.
3. `run.py sheets` shuffles the findings of all arms. A `slop-judge` agent sees file, line and problem, but not the arm or the
   evidence. A second one reads the full reports and says which false claims each calls true. Reports can give their arm away by
   their style, so that second verdict isn't fully blind.
4. `run.py score` counts a hit when the judge names the defect and the code confirms the place, within 3 lines.

**Tokens.** *Leaf* is the size of a run's last request. *Processed* adds up every request, cached input included.

## Known limits

- The judges are the same kind of model as the agents they judge. A tenth of the labels is checked by hand.
- The scan for forbidden places reads commands, not results. It is a check afterwards, not a lock.
- An agent starts in this repository's folder, not in its project. The message gives absolute paths, and a command that
  names the repository voids the run, but a bare `ls` would not be noticed.
- Checking the proofs that version 2 writes comes with version 2 (PR 2), because it needs that version's report format.

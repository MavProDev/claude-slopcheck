# 00 — Handoff: Slopcheck modernization (tool 2 of 7)

Resumable record. A fresh session starts at "How to resume".

## Phase table

| Phase | Status + date | Output |
|---|---|---|
| 1 Audit | done 2026-12-24 | `audit/01-AUDIT.md` |
| 2 Research | done 2026-12-24 | `audit/02-RESEARCH.md` |
| 3 Plan | approved 2026-12-25 (revision 4) | `audit/03-PLAN.md` |
| 4 Build | PR 1 (#3) merged 2026-12-25; first four pilot runs done 2026-12-25; PR 2 (new `SKILL.md`) in progress | integration branch `modernize/slopcheck`, release PR #2 |
| 5 Prove and release | not started | — |
| 6 ClaudeSuite sync | not started | — |
| 7 Finish | not started | — |

## Open PRs

| Branch | Base | PR | CI | Review | Next step |
|---|---|---|---|---|---|
| `modernize/slopcheck-audit` | `modernize/slopcheck` | #1 | none (no CI yet) | three reviews in `audit/reviews/` | merged 2026-12-25 |
| `modernize/slopcheck` | `master` | #2 | green | full review before release | stays a draft until the release |
| `modernize/slopcheck-pr1-harness` | `modernize/slopcheck` | #3 | green | `audit/reviews/pr1-harness.md` | merged 2026-12-25 |
| `modernize/slopcheck-pr2-skill` | `modernize/slopcheck` | see the PR list | see the PR | not started | pilot records are in `eval/runs/`; write `SKILL.md`, then the two version 2 pilot runs |

## Key facts

| Fact | Source |
|---|---|
| Live branch `master` at `0204ba5`; it was the only branch; no issues, PRs, releases or CI runs | git and the GitHub API, 2026-12-24 |
| The CLI (1.4.0 source) and the site's manual command install only `master/SKILL.md` | ClaudeSuite `718077f`, `cli/index.js`, `src/data/skills.ts` |
| `SKILL.md`: 522 lines, 4,195 words, 29,490 bytes; description 269 characters | measured |
| 158 items, 25 smells, 19 personas | counted by script |
| `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1` here, so an eval agent can't start agents | environment, 2026-12-24; same as the Enhance cycle |
| A session can't merge into the live branch on a relayed yes; the owner merges | Enhance handoff |

Harness facts (2026-12-24): ordinary subagents start at about 82,500 tokens. A lean custom agent added mid-session
wasn't found in two tries, although the docs say it loads within seconds. So the pilot needs a session started on the `bench`
branch. Finished agents hand their report back in a `SubagentHandback` tool call, not as text.

Pilot facts (2026-12-25): lean agents load in a session started on `bench`. A run took 4 or 5 requests, 20,731 to 33,675 leaf and
59,245 to 108,052 processed tokens. Version 1 and the plain request both found 12 of 12 defects with no false alarms: dev is too easy
to separate tools, so the held-out projects must be harder. Details: `eval/runs/pilot-a/README.md` on the PR 2 branch.

## Owner decisions

See `03-PLAN.md` section 10. Program-wide words that shape it (relayed 2026-12-23): "Do good work and create a solid product
without overengineering." and "they need to be useful, in today and future claudecode."

## Environment and network

Run `python3 -I -m unittest discover -s tests`, `python3 -I tests/check_skill.py` and `python3 -I eval/corpus.py`. Needs git,
Node, Go and Python 3.9 or later. Commits: author MavProDev with the GitHub noreply address, no AI trailers.

## Owner actions

None yet.

## Program ledger

Written at the end.

## How to resume

The orchestrator holds the session ids and the event ids of the program prompt; they aren't recorded in this public repo.

> Resume the Slopcheck modernization (tool 2 of 7).
> 1. The session starts on branch `bench`, which holds only the agent files. Clone the repository into `/home/user/work/harness`, check
>    out `modernize/slopcheck`, or the newest open PR branch in "Open PRs", and set `git config user.name MavProDev` and the GitHub noreply address.
> 2. Recover the program prompt with `get_event`, never from memory. Read this file, `03-PLAN.md` sections 6 and 10, and `eval/README.md`.
> 3. Continue at the first phase in the table that isn't done. For the pilot: `run.py prep --root <scratch>/a --projects dev1 dev2
>    --arms v1 plain`, one `slop-leaf` agent per message. Start with a single run and `collect` it before the other three, to
>    see that real lean-agent logs are read correctly. Then `collect`, `sheets`, one `slop-judge` per message, `score`.
>    Commit `eval/runs/` after every step.

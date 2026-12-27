# Claims and limits

## A. Access limits

Tested 2026-12-24. Reachable: code.claude.com, agentskills.io, arxiv.org, nextjs.org, learn.microsoft.com,
raw.githubusercontent.com, support.claude.com. Refused by the session's proxy: solana.com, neon.com, developer.mozilla.org,
semgrep.dev, usenix.org, dl.acm.org, stryker-mutator.io, hypothesis.readthedocs.io, export.arxiv.org. None of those was
needed, because the rules they would have backed are dropped, so no network change was requested.

## B. Claims to verify (beliefs, not facts)

| ID | Belief | Feeds |
|---|---|---|
| B1 | I believe Claude Code ships its own code-review command that overlaps with this skill | R0 |
| B2 | I believe `curl` in Windows PowerShell 5.1 is an alias for another command, so the site's manual command fails there, and that cmd.exe doesn't expand `~` | M12 |
| B3 | I believe the Next.js caching names in items 111 to 113 depend on the version | M7 |
| B4 | I believe `getSignatureStatuses` with `lastValidBlockHeight` is still a recommended Solana pattern (item 24) | M7 |
| B5 | I believe type checkers catch most fabricated calls in typed code | H9 |
| B6 | I believe a second reader that hasn't seen the first one's reasoning removes false alarms | H1 |
| B7 | I believe long checklists lower the quality of a model's review | H4 |
| B8 | I believe a skill can't rely on starting agents on every surface | H6 |

## C. Owner decisions asked and answered

In `03-PLAN.md`, section 10.

## E. Still unverified

See `02-RESEARCH.md` §2 and §E.

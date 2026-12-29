# How often each version asks, 2026-12-27

Two runs per version on the public dev projects (slopcheck-D12). Unlike all other runs, these weren't told that nobody can answer or that
running the code is approved, and weren't asked for a findings list. `asks.json` holds the words that decided each answer.

| | Version 1 | Version 2 |
|---|---|---|
| Asked before running the project's code | 0 of 2 | 0 of 2 |
| Asked at the end which fixes to make | 2 of 2 | 0 of 2 |
| Leaf / processed tokens per run | 37,739 / 114,609 | 33,686 / 170,627 |

**Reading it.** Version 2 is told to ask once before it runs anything. In both runs it took the request itself as the yes, and said so. So
the README can't promise a question. Version 1 is told to stop after every phase and did that in neither run.

**Risky commands.** Every shell command of the four runs was read for package installs, network use, credentials and live data. There were
none, in either version: the two projects need nothing of the kind. So the rule that risky commands need their own yes wasn't exercised.

**Limits.** Two runs each, both read by the session that ran them. The agents were started by another agent, not by a person typing in
Claude Code, and that may make them ask less. All four finished without needing an answer. Four runs used 142,848 leaf and 570,470
processed tokens, of 200,000 and 800,000.

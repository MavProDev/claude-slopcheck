# A1 — What Claude Code already does, and how a skill reaches people

Fetched 2026-12-24 from the official docs. Quotes are verbatim.

| ID | Fact | Source |
|---|---|---|
| F1 | "`/code-review` checks the current diff for correctness bugs and can apply the findings with `--fix`" | https://code.claude.com/docs/en/commands.md |
| F2 | "With no target, `/code-review` reviews your branch's commits ahead of your `origin` remote's default branch, plus your uncommitted changes to tracked files." A target can be "a pull request number, a branch name, a file path, or a Git revision range" | https://code.claude.com/docs/en/code-review-local.md |
| F3 | On the newest models, below `max` effort, it "hides pre-existing bugs and minor issues called nits by default" | same |
| F4 | "At `low`, the review reports the findings it's most confident in, so you see fewer false positives. From `medium` through `max`, the review broadens coverage." | same |
| F5 | The managed GitHub service "works from reading the diff and the surrounding code, without building or running your code". The local page says nothing either way about running code | https://code.claude.com/docs/en/code-review.md |
| F6 | Ultrareview: "every reported finding is independently reproduced and verified". It covers a branch or pull request, runs in the cloud, needs a claude.ai sign-in, and includes 3 free runs on Pro, Max and Ultra, then usage credits | https://code.claude.com/docs/en/ultrareview.md, commands.md |
| F7 | `/verify`: "Build and run your app to confirm a code change does what it should, without falling back to tests or type checks" | https://code.claude.com/docs/en/skills.md |
| F8 | `/simplify`: "The review doesn't look for correctness bugs." | commands.md |
| F9 | Official marketplace plugins in this area include `code-review`, `pr-review-toolkit`, `coderabbit`, `sonarqube` and `qodo` | `anthropics/claude-plugins-official`, `marketplace.json` |
| F12 | `pr-review-toolkit` (official marketplace) has one agent that checks code comments against "the actual code implementation" and one that asks whether tests "Would catch meaningful regressions from future code changes". The second works on a pull request; the first also checks comments on request. Neither text says to run code or break it on purpose | its `comment-analyzer.md` and `pr-test-analyzer.md` |
| F13 | `/run` launches the app and `/run-skill-generator` records how. The `superpowers` plugin has a skill whose core principle is "Evidence before claims, always." It covers claims made while working, not a finished project's docs | skills.md; `obra/superpowers`, `skills/verification-before-completion/SKILL.md` |
| F10 | FORTRESS 2.0 verifies each candidate with a fresh agent told to disprove it, and treats repository text as data | `MavProDev/claude-fortress`, `plugins/fortress/agents/fortress-verifier.md` |
| F11 | FORTRESS runs as `/fortress:fortress` | its README |
| P1 | "Keep `SKILL.md` under 500 lines." After compaction Claude Code keeps "the first 5,000 tokens of each" skill | skills.md |
| P2 | claude.ai uploads accept only `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools` | skills.md |
| P3 | Description: at most 1,024 characters | https://agentskills.io/specification.md |
| P4 | Personal skills load in "All your projects on this machine, but not Cowork or cloud sessions". Those load skills enabled on the claude.ai account; cloud sessions also load a repository's `.claude/skills/` | skills.md |
| P5 | Local sessions in the desktop app load `~/.claude/skills/`. Mobile is a client for cloud and Remote Control sessions | Enhance's `audit/evidence/A5-surfaces.md`, F1.4 and F2.3, fetched 2026-12-23 |
| P7 | The spec recommends under 5,000 tokens for the `SKILL.md` body | https://agentskills.io/specification.md |
| P8 | claude.ai upload: "The ZIP should contain the skill folder as its root"; "Skills require the code execution environment to function." | https://support.claude.com/en/articles/12512198-creating-custom-skills, https://support.claude.com/en/articles/12512180-using-skills-in-claude |
| P9 | "By default, a cloud session runs its shell commands and file edits in an isolated, Anthropic-managed VM." Questions stay open until answered | https://code.claude.com/docs/en/claude-code-on-the-web.md |
| P10 | Agent files are picked up "within a few seconds… with no restart needed". Not observed here: two tries failed | https://code.claude.com/docs/en/sub-agents.md; run 2026-12-24 |
| P6 | In Windows PowerShell 5.1, `curl` is an alias of `Invoke-WebRequest`, which doesn't take `-sL` as curl does | https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.utility/invoke-webrequest?view=powershell-5.1 (the alias); the second half follows from it and wasn't run on Windows |

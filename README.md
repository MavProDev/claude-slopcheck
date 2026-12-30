# Slopcheck

**Would your tests notice if your code broke? Slopcheck breaks it in a scratch copy and finds out.**

A skill for Claude Code. It takes the claims a project makes about itself, runs the code to test each one, and checks whether
the tests would catch a break.

## Does it help?

<!-- measured -->
Compared with just asking Claude to "check whether this project really works, and prove it":

| | Slopcheck | Just asking |
|---|---|---|
| Tests that can't catch a break, found | **16 of 18** | 6 of 18 |
| False claims in the docs, found | 36 of 36 | 36 of 36 |
| Ordinary logic bugs, found | 16 of 18 | 18 of 18 |
| False alarms | 0 | 0 |

**It costs about twice as much:** 2.2 times the tokens (the text the model reads and writes, which counts towards your usage).
If you only want to know whether the docs are true, just ask. Slopcheck is for finding out whether you can trust the tests.

The plain request didn't mention tests. We didn't try asking directly "would my tests catch a break?", which may close some of
the gap.
<!-- /measured -->

The counts add up two runs per project: 18 means 9 different defects, each looked for twice. The projects are small, with bugs
put in on purpose. [How it was measured](eval/results/2.0.0-2026-12-27/METHOD.md),
with every report and answer.

## Install

Run `npx claudesuite install slopcheck` in a terminal (it needs [Node.js](https://nodejs.org)). Or make the folder
`~/.claude/skills/slopcheck/` and copy [SKILL.md](SKILL.md) into it. To have it in one project only, use that project's
`.claude/skills/slopcheck/` instead.

To update from version 1, do the same again. If you had cloned this repository into the skill folder, replace the folder with
`SKILL.md` alone.

For claude.ai, upload [slopcheck.zip](slopcheck.zip). Code execution must be on, and it can only check files you upload.

Tested on Linux with Python, JavaScript and Go projects, by giving agents the skill file. Not verified: an installed copy
started by typing the command, running it on Windows (installing there works), macOS, the desktop app, claude.ai, and other languages.

## Use

In Claude Code, inside your project:

| Type | It checks |
|---|---|
| `/slopcheck` | the 8 claims that matter most |
| `/slopcheck 3` | that many claims |
| `/slopcheck focused X` | only claims about X |
| `/slopcheck diff` | what your current change says it does, and whether the tests would notice if it broke |

Only plain `/slopcheck` was measured. The others were tried once each on an earlier draft.

You get a table of claims (held, broken, or not checked) and, for each problem, a command you can run to see it yourself:

> | Claim | Result | Would a test notice? |
> |---|---|---|
> | Orders of 5000 cents or more ship free | broken at exactly 5000 | no |
>
> **An order of exactly 5000 cents is charged shipping.** Status: proved.
> Proof: `node packages/cli/src/main.js fee 5000 500`. Shows `100`. Should show 0.

That is shortened from [a real report](eval/runs/questions/r96483b67.md). It is told to change nothing in your project and to
suggest fixes only.

## Before you run it

**It runs your project's code, and it may not ask first.** It is told to ask once, but in our tests it took your request as the
yes. Claude can also start it by itself when you ask something like "does this project do what its README says?". It is told to
work in a scratch copy with your environment variables stripped. These are instructions to the model, not a sandbox.
Use it only on code you would run yourself.

Whether Claude Code itself asks you depends on its [permission mode](https://code.claude.com/docs/en/permission-modes). Manual
mode asks before most shell commands. Auto mode, where many sessions start, has a classifier review them instead of you.
`bypassPermissions` skips nearly all prompts. To see each command first, switch to Manual mode before you start.

## Known limits

- It can mention harmful behaviour without listing it as a finding, if no document promises otherwise.
- It checks 8 claims by default and lists the rest as not checked.
- Every project in the test turned out to have real problems. So "no false alarms" doesn't show how it behaves when there is
  nothing to find.
- If your project holds links to files by their full path, an edit in the scratch copy could reach the original file.

## What to use instead

- Bugs in a change: Claude Code's own `/code-review`
- Security: [Fortress](https://github.com/MavProDev/claude-fortress)

[Changes](CHANGELOG.md) · [MIT](LICENSE)

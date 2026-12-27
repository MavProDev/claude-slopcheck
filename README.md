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

**It costs about twice as much:** 2.2 times the tokens. If you only want to know whether the docs are true, just ask. Use
Slopcheck when you want to know whether you can trust the tests.
<!-- /measured -->

Small test projects with planted defects, two runs each. [How it was measured](eval/results/2.0.0-2026-12-27/METHOD.md),
with every report and answer.

## Install

`npx claudesuite install slopcheck`, or copy [SKILL.md](SKILL.md) to `~/.claude/skills/slopcheck/SKILL.md`.

For claude.ai, upload [slopcheck.zip](slopcheck.zip). Code execution must be on, and it can only check files you upload.

Tested on Linux, by giving agents the skill file. Not verified: Windows, macOS, the desktop app and claude.ai.

## Use

| Type | It checks |
|---|---|
| `/slopcheck` | the 8 claims that matter most |
| `/slopcheck 3` | that many claims |
| `/slopcheck focused X` | only claims about X |
| `/slopcheck diff` | what your current change says it does, and whether the tests would notice if it broke |

You get a table of claims (held, broken, or not checked) and, for each problem, a command you can run to see it yourself.
It is told to change nothing in your project and to suggest fixes only.

## Before you run it

**It runs your project's code, and it may not ask first.** It is told to ask once, but in our tests it took your request as the
yes. It works in a scratch copy with your environment variables stripped. These are instructions to the model, not a sandbox:
in modes that don't prompt, nothing stops the project's code. Use it only on code you would run yourself.

## Known limits

- It can mention harmful behaviour without listing it as a finding, if no document promises otherwise.
- It checks 8 claims by default and lists the rest as not checked.

## What to use instead

- Bugs in a change: Claude Code's own `/code-review`
- Security: [Fortress](https://github.com/MavProDev/claude-fortress)

[Changes](CHANGELOG.md) · [MIT](LICENSE)

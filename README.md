# Slopcheck

**Your README says it works. Your tests say it works. Slopcheck checks both.**

A skill for Claude Code. It takes the claims a project makes about itself, runs the code to test each one, and breaks the code
in a scratch copy to see whether the tests notice.

> Version 2 is being built on this branch and hasn't been measured yet. This page gets its results before the release.

## Use

| Type | It checks |
|---|---|
| `/slopcheck` | the 8 claims that matter most |
| `/slopcheck 3` | that many claims |
| `/slopcheck focused X` | only claims about X |
| `/slopcheck diff` | what your current change says it does, and whether the tests would notice if it broke |

You get a table of claims (held, broken, or not checked) and, for each problem, a command you can run to see it yourself.
It never fixes anything unless you ask.

## Before you run it

It asks once, then runs your project's code in a scratch copy with your environment variables stripped. These are
instructions to the model, not a sandbox. In modes that don't prompt, nothing stops the project's code. Use it only on code
you would run yourself.

## What to use instead

- Bugs in a change: Claude Code's own `/code-review`
- Security: [Fortress](https://github.com/MavProDev/claude-fortress)

## Install

`npx claudesuite install slopcheck`, or copy [SKILL.md](SKILL.md) to `~/.claude/skills/slopcheck/SKILL.md`.

For claude.ai, upload [slopcheck.zip](slopcheck.zip). Code execution must be on, and it can only check files you upload.

[MIT](LICENSE)

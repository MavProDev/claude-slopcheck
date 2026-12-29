# Changes

## 2.0.0

A rebuild. Version 1 was a long checklist to read through. Version 2 is a short procedure that runs things.

- It collects what the project claims, runs the code to test each claim, and breaks the code in a scratch copy to see whether
  the tests notice.
- Every problem marked `proved` comes with a command you can run to see it.
- Each claim is reported as held, broken or not checked. A claim that was only read counts as not checked.
- New: `/slopcheck 3` (that many claims) and `/slopcheck diff` (what the current change says it does).
- `/slopcheck quick` and `/slopcheck slop` still work. Both now check 3 claims.
- It no longer stops for approval between phases. **It may run your project's code without asking first**, so use it only on code
  you would run yourself.
- Claude can still start it by itself, now for questions about whether a project, its docs or finished work hold up.
- It uses more tokens than version 1: about a quarter more in a small pilot, about half more in another four runs.
- To update, install it again. See the README if you had cloned the repository into your skill folder.
- Gone: the phases, the checklist, the personas, and rules about specific frameworks that had no source.
- Old `.slopcheck/` folders are left alone and no longer used.
- [Measured](eval/results/2.0.0-2026-12-27/METHOD.md) against just asking. It wasn't measured against version 1, apart from a
  small pilot of an early draft, where both found all 12 planted defects.

## 1

The first version. Its last commit is `0204ba5`.

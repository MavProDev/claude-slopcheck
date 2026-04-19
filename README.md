# /slopcheck

**Claude Code skill that audits any codebase for correctness, legitimacy, and AI-slop patterns.**

Sibling to [`/fortress`](../fortress/) (security auditor). Where `/fortress` asks "how would an attacker break this?", `/slopcheck` asks **"does this actually work, or is it AI-generated code that happens to compile?"**

---

## What it does

One command runs a 7-phase audit against any codebase:

0. **Recon** — auto-detect stack, map files, read project docs.
1. **System Mapping** — six textual diagrams (data flow, trust boundaries, state machine, dependency graph, error paths, money flow).
2. **Master Checklist** — 158-item stack-adapted checklist (PASS / FAIL / N/A / UNVERIFIABLE).
3. **Truth Verification** — does the UI match the backend? does the doc match the code? does the test encode spec?
4. **AI-Slop Smell Sweep** — 25-pattern catalog (fabricated imports, trampolines, phantom guards, etc.) with hit density.
5. **Self-Verification** — re-check every finding; downgrade/remove anything speculative.
6. **Report** — structured, severity-graded, evidence-backed. Trust Verdict at the end.

Every finding includes `file:line` + reproducible evidence. Every phase ends with a propose-and-approve gate. **The skill never auto-fixes.**

---

## Install

### Global (all projects)

```bash
mkdir -p ~/.claude/skills/slopcheck
# copy SKILL.md and README.md into that directory
```

Or clone this repo (if released) directly into `~/.claude/skills/slopcheck/`.

Restart Claude Code so the skill loads.

### Per-project

```bash
mkdir -p .claude/skills/slopcheck
# copy SKILL.md and README.md into that directory
```

---

## Use

```
/slopcheck            Full protocol — all 7 phases, all applicable auditors
/slopcheck quick      Phases 0-4 + 6 — truth verification skipped; faster
/slopcheck focused X  Full protocol scoped to area X (e.g. "focused money-math")
/slopcheck slop       Only Phase 4 — pure AI-slop sweep
```

**Default is full.** `quick` for mid-development sanity checks. `focused` for deep-diving a specific concern. `slop` as a post-AI-diff gut check.

### Trigger phrases
Claude may auto-invoke on natural language like: *"does this work?"*, *"is this legit?"*, *"slop check this"*, *"smell test"*, *"correctness audit"*. You can also invoke directly with `/slopcheck`.

---

## Example output (fabricated, for illustration)

```
## CRITICAL (silent wrong result / fabricated functionality)

CRITICAL-1 — Token-2022 close instructions invisible to verification parser
  file:  src/lib/solana.ts:544
  evidence: parser matches parsed.program === "spl-token" only
  repro: a 10-account Token-2022 sweep will confirm on-chain but record 0 reclaims in DB
  fix: match both "spl-token" and "spl-token-2022"
  surfaced by: Phase 2 checklist item 34, Phase 3 truth #2

## POSITIVE (confirmed working well)

- Treasury hardcode + env cross-check refuses to boot on mismatch (solana.ts:67)
- Atomic DB insert with lifetime-count TOCTOU defense (db.ts recordSweepAtomic)
- Pre-submit cryptographic transaction structure verification

Trust Verdict: The dominant user path works. Token-2022 users get their SOL on-chain
but the DB silently under-records. One-line parser fix closes the gap.
```

---

## Relation to `/fortress`

| Dimension | `/fortress` | `/slopcheck` |
|---|---|---|
| Core question | "How would an attacker break this?" | "Does this actually work?" |
| Personas | Attacker squads | Auditor squads |
| Primary finding | Vulnerabilities | Correctness bugs, hallucinated code, spec/impl drift |
| When to invoke | Before launch | After heavy AI coding, before trusting output |

Run `/slopcheck` first, `/fortress` second. Correctness precedes security.

---

## Design principles

1. **Proof or it didn't happen** — every finding has file:line evidence.
2. **Propose-and-approve** — findings are proposals; humans approve fixes.
3. **Truth beats thoroughness** — fewer verified findings > many speculative ones.
4. **Stack-agnostic** — React, Python, Rust, Solana, anything.
5. **Docs over memory** — consult official docs for framework claims.
6. **Self-verification is the backbone** — AI audits without verification produce confident slop.
7. **Silent-success filter first** — "Can the user take an action, see success, get the wrong result?"
8. **Via negativa** — prefer removing slop over adding guards.

---

## Contributing

Issue reports and PRs welcome. Useful contributions:

- New auditor personas with clear trigger conditions.
- Stack-specific checklist items for languages/frameworks not well-covered.
- New AI-slop smells surfaced by running the skill on real codebases.
- Mental walkthroughs for additional project types (iOS, Rust, Go, etc.).

When proposing a new finding pattern: include the `file:line` from a real codebase where it was found, not a hypothetical.

---

## License

MIT. Fork it, remix it, ship it.

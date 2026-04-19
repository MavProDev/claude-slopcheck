---
name: slopcheck
description: Audits any codebase for correctness, legitimacy, and AI-slop patterns. Produces an evidence-backed findings report with propose-and-approve. Complements /fortress (security). Trigger on "does this work", "is this legit", "slop check", "correctness audit", "smell test".
---

# /slopcheck — Correctness, Legitimacy & AI-Slop Auditor

## 1. What This Is

`/slopcheck` is a universal audit protocol for **correctness, legitimacy, and AI-slop detection** delivered as a Claude Code skill. One command runs a multi-phase audit against any codebase — regardless of language, framework, or domain. It auto-detects the project's stack, assembles specialized auditor squads (not attacker squads), requires proof-of-evidence for every finding, self-verifies against false positives, and produces a structured report with propose-and-approve checkpoints.

The core question `/slopcheck` answers:

> **"Does this damn thing actually work, or is it AI-generated code that happens to compile?"**

### What `/slopcheck` is NOT
- **Not a security tool.** `/fortress` owns security. If a finding smells like XSS, SQLi, CSRF, auth bypass, or anything adversarial, redirect to `/fortress`.
- **Not a replacement for tests.** Tests verify correctness against a spec; `/slopcheck` verifies *legitimacy* — that the code does what it claims, that claims match reality, and that AI wasn't hallucinating its way through.
- **Not a CI gate.** Too thorough for per-commit. Run on-demand: after heavy AI-assisted coding, before trusting a large diff, before a release.
- **Not a linter.** Linters catch style; `/slopcheck` catches invariant drift and fabricated functionality.
- **Not a vulnerability scanner.** CVE lookup is a scanner's job.

### Relationship to `/fortress`

| Dimension | `/fortress` | `/slopcheck` |
|---|---|---|
| Core question | "How would an attacker break this?" | "Does this actually work as claimed?" |
| Personas | Attacker squads | Auditor squads |
| Primary finding | Vulnerabilities | Correctness bugs, hallucinated code, spec/impl drift |
| Worst-case failure | User gets attacked | User takes an action, sees success, gets wrong result |
| When to invoke | Before launch, before release | After heavy AI coding, before trusting output |

Run `/slopcheck` first (correctness precedes security), then `/fortress`.

---

## 2. Design Principles

### 1. Proof or It Didn't Happen
Every finding includes `file:line` + reproducible evidence. Speculation without evidence gets downgraded or removed in Phase 5. If you can't prove it, it's not a finding.

### 2. Propose-and-Approve
`/slopcheck` never auto-fixes. Every finding is a proposal. The human with skin in the game reviews and approves before any code changes. **This is non-negotiable.** Baked into the skill's architecture as a hard gate.

### 3. Truth Beats Thoroughness
A smaller set of verified findings beats a larger set of speculative ones. Phase 5 deliberately prunes confident-sounding guesses.

### 4. Stack-Agnostic
Works on a React dashboard, Python CLI, Rust backend, Solana dApp, smart contract, Go microservice, or static site. The auditor library adapts to what the code actually is.

### 5. Docs Over Memory
For framework-specific claims, consult official docs rather than trusting the LLM's training data. Frameworks evolve; training data doesn't.

### 6. Self-Verification Is the Backbone
AI audits without self-verification produce confident slop — the exact failure mode this skill hunts. Phase 5 isn't optional.

### 7. Silent-Success Filter First
The highest-priority finding filter for any fund-moving or action-taking system: *"Can the user take an action, see success, and get the wrong result?"* For financial apps: *"Can the user sign something, see success, and walk away poorer?"*

### 8. Via Negativa
The best correctness improvements are removals — dead code, premature abstractions, redundant defensive checks, fabricated edge cases. Bias toward "delete this slop" over "add this guard."

---

## 3. The 7 Phases

Each phase has an explicit **exit criterion** and a **propose-and-approve checkpoint** before the next phase begins.

### Phase 0 — Recon
**Goal:** Understand the project without being told.

- Auto-detect stack: language, framework, runtime, package manager, build system.
- Map files (skip `node_modules`, build artifacts, vendored deps).
- Read `README.md`, `CLAUDE.md`, `AGENTS.md`, `CONTRIBUTING.md`, any `docs/` directory.
- Identify scope: money flows, UI, APIs, DB, external services, AI integrations.
- Check for prior-audit state in `.slopcheck/` (antifragile memory).

**Exit criterion:** Context summary presented to user and approved.

### Phase 1 — System Mapping
**Goal:** Six textual maps that any reviewer can reconstruct.

1. **Data-flow diagram** — where does input enter, where does output leave?
2. **Trust-boundary map** — client vs server, authenticated vs anonymous, server-authoritative vs user-asserted values.
3. **State machine** — primary flow's states and transitions; mark any dead ends.
4. **Dependency graph** — which modules depend on which; flag circular imports.
5. **Error-path map** — for each `throw`, the catch site and user-visible outcome.
6. **Money-flow diagram** (if applicable) — every value-moving path, end-to-end.

**Exit criterion:** All six maps inline in the working report.

### Phase 2 — Master Checklist
**Goal:** Apply the stack-adapted 158-item checklist (Appendix A).

Each item gets one of four verdicts:
- **PASS** — evidence of correct handling.
- **FAIL** — evidence of missing or incorrect handling (must include file:line).
- **N/A** — item does not apply to this stack or scope.
- **UNVERIFIABLE** — item applies but cannot be checked in-session (explain why).

**Exit criterion:** Every checklist item has a verdict.

### Phase 3 — Truth Verification
**Goal:** Answer four truth questions with evidence.

1. **Does the UI match the backend?** — trace every user-visible claim to the server code that produces it.
2. **Does the backend match the actual system of record?** — chain, DB, external API, whatever the source of truth is.
3. **Does the doc match the code?** — README / design docs / code comments vs actual behavior.
4. **Does the test encode spec or mirror implementation?** — test-as-specification vs test-as-implementation-snapshot.

**Exit criterion:** Each truth has an answer backed by cited evidence.

### Phase 4 — AI-Slop Smell Sweep
**Goal:** Run the 25-smell catalog (Appendix B) across the codebase.

For each smell, grep/analyze and report hits. Compute per-file and per-module hit density. Flag hot spots. Note the meta-smell (polish-vs-substance gap).

**Exit criterion:** All 25 patterns checked; hit density computed.

### Phase 5 — Self-Verification
**Goal:** Every finding re-checked. Framework claims re-checked against official docs.

- For every FAIL in Phase 2, re-read the cited file:line and confirm the defect.
- For every framework-behavior claim, consult the framework's current documentation.
- Downgrade speculative findings to a "Speculative" tier or remove them.
- Cross-check findings from different phases — same issue flagged twice is high-confidence; found once is medium; found once and unverified is low.

**Exit criterion:** Every finding either survived verification or is explicitly withdrawn with a one-line reason.

### Phase 6 — Report
**Goal:** Structured, severity-graded, evidence-backed findings.

Report format:
```
## CRITICAL   (silent wrong result / fabricated functionality in money path)
## HIGH       (spec/impl drift with user-visible impact)
## MEDIUM     (correctness gap, user-invisible or mitigated)
## LOW        (code hygiene with correctness implications)
## ENHANCEMENT (not a bug; would improve legitimacy)
## POSITIVE   (confirmed working well — honesty matters)
```

Each finding:
- ID, severity, category
- `file:line` reference
- Evidence / reproduction
- Recommended fix (code-level, specific)
- Which phase(s) surfaced it

End with a **Trust Verdict:** one paragraph on whether the app actually works as claimed.

**Exit criterion:** Report written; propose-and-approve gate presented. Recommend running `/fortress` as the next step.

---

## 4. Universal Auditor Library

Auditor personas — not attacker personas. Squads are assembled based on Phase 0 findings.

### Always active

| Auditor | Perspective |
|---|---|
| **The Cold Reader** | Reads code with no prior context. Flags anything that doesn't make sense standalone. |
| **The Doc-Matching Inspector** | Compares README / docs / comments against code behavior. Hunts drift. |
| **The Fabrication Hunter** | Hunts hallucinated imports, phantom APIs, methods that don't exist in the installed version. |
| **The Truth Tracer** | Traces claims: UI → backend → data → external system. Flags any drift at any hop. |
| **The Invariant Auditor** | Identifies implicit invariants. Checks they're enforced or asserted. |
| **The Test Skeptic** | Reads tests. Asks: does this encode specification or mirror observed implementation output? |
| **The Error-Path Auditor** | For every throw, traces the catch and the user-visible outcome. |
| **The State-Machine Completer** | Enumerates states and transitions. Finds dead ends requiring manual intervention. |
| **The Dependency Archaeologist** | Audits dependencies for hallucinations, abandonment, licensing drift, CVE drift. |

### Conditionally active (activated by Phase 0 findings)

| Auditor | Trigger |
|---|---|
| **The Money-Math Inspector** | Any financial operation: BigInt vs Number, rounding direction, tier-boundary math, idempotency. |
| **The Contract Matcher** | Client/server split: frontend request shape vs backend expected shape, response types vs runtime. |
| **The Concurrency Analyst** | Serverless, parallel, or async-heavy code: shared state, race windows, TOCTOU gaps. |
| **The DB Integrity Auditor** | Any DB: schema vs code, transaction scoping, isolation levels, migration reversibility. |
| **The Framework Convention Inspector** | Any framework: idiom correctness for the specific version in use. |
| **The Mobile Reality-Checker** | Mobile-facing: signing popups, deep-link fallbacks, escape hatches when the happy path fails. |
| **The Observability Auditor** | Any production system: "given only logs, can I reconstruct why user X's operation failed?" |
| **The Blockchain Reality-Checker** | Any on-chain operation: does the tx land? does the fee transfer? does the UI match the chain? |
| **The CLI / Script Reality-Checker** | CLI tools: argument validation, exit codes, signal handling, pipe/redirect correctness. |
| **The AI / LLM Output Auditor** | Systems that consume LLM output: parsing assumptions, unchecked content, prompt-response drift. |

Add or remove based on research-doc insights. Preserve the pattern: universal auditor roles, not narrow task checks.

---

## 5. Intensity Levels

```
/slopcheck            Full protocol — all 7 phases, all applicable auditors
/slopcheck quick      Phases 0-4 + 6 — truth verification skipped; faster
/slopcheck focused X  Full protocol scoped to area X (e.g. "focused money-math")
/slopcheck slop       Only Phase 4 — pure AI-slop sweep
```

**Default is full.** `quick` is for mid-development sanity checks. `focused` is for deep-diving a specific concern. `slop` is the fastest — run after a heavy AI-generated diff.

---

## 6. Output Artifacts

### In-conversation
- Phase 0 context summary
- Phase 1 system maps
- Phase 2 checklist roll-up
- Phase 3 truth verifications
- Phase 4 slop-smell hit density
- Phase 5 self-verification summary
- Phase 6 findings report + trust verdict

### On disk (optional, antifragile)
```
.slopcheck/
  last-audit.md        Date, findings summary, what was fixed, what was deferred
  known-patterns.md    Project-specific patterns learned (framework idioms, known false-positive triggers)
  deferred.md          Known issues intentionally not fixed, with reasoning
```

Each audit's debrief feeds the next audit's recon — `/slopcheck` gets smarter per project over time.

---

## 7. What `/slopcheck` is NOT (reprise)

- Not a security tool → redirect to `/fortress`.
- Not a replacement for tests.
- Not a CI gate.
- Not a linter.
- Not a vulnerability scanner.
- Not opinionated about your architecture — it audits what exists, it doesn't refactor.

---

## Appendix A — Master Checklist (158 items)

Items are grouped by category. Each is stated in universal language with stack-specific examples as sub-bullets. For every item: verdict = PASS / FAIL / N/A / UNVERIFIABLE.

### A. Funds / Money (if applicable)
1. Arbitrary-precision integers used for monetary quantities where precision matters.
   - *Example:* BigInt for lamports / satoshis / wei.
2. No precision-lossy coercion in money paths (e.g. `Number(bigint)`).
3. Integer arithmetic for fee math. No floating-point percentages in money code.
4. Rounding direction explicit and documented (floor / round / ceil) and consistent.
5. No double-rounding when a value flows through multiple tier calculations.
6. Cascading tier boundaries have no gaps or overlaps.
7. Tier-bound inputs validated for 0, negative, NaN, Infinity.
8. Treasury / recipient address loaded from env and validated against a hardcoded expected value.
9. Treasury validated by the chain's address-constructor (e.g. `PublicKey`, checksum-address parse).
10. Idempotency mechanism on fund-moving operations (idempotency key, client UUID, server-side dedup).
11. Rent / reserve amounts pulled from chain state, not hardcoded constants that can drift.
12. Fee computed server-side. Client-sent fee values are ignored or re-verified.
13. Server-side fee calculation is bounded — client cannot negotiate a lower fee.
14. Explicit refund / revert path for partial failures.
15. Required outgoing transfers are guaranteed present (not conditional on client behavior).
16. Multi-batch fee sums equal the computed total (last batch carries the remainder).
17. Fee transfer cannot be stripped by the client before signing.
18. Priority / network fees not double-counted as platform revenue.

### B. Blockchain / Web3 (if applicable — Solana sub-bullets as examples)
19. ATA / token-account creation is idempotent across repeated calls.
    - *Solana:* `createAssociatedTokenAccountIdempotent`.
20. Close-account / similar destructive ops surface an error when preconditions fail (e.g. non-zero balance).
21. Blockhash / nonce commitment matches preflight commitment on send.
22. Preflight commitment is explicit on every send.
23. `skipPreflight` false, or an explicit simulation step ran first.
24. Confirmation uses `getSignatureStatuses` + `lastValidBlockHeight` (or equivalent), not the deprecated single-commitment API.
25. Compute budget instructions (limit + price) on every write transaction.
26. Priority fee derived from live recent-fees telemetry, or documented as intentionally flat.
27. Address equality uses `.equals()` or strict byte compare, not `===`.
28. Instruction order is deterministic and documented (e.g. ComputeBudget → close-accounts → fee transfer).
29. Address construction wrapped in try/catch or explicitly validated.
30. RPC provider has fallback or documented single-provider risk.
31. No floating-point SOL → lamport conversion.
32. `feePayer` explicitly set.
33. Fresh `recentBlockhash` per transaction.
34. Alternative program IDs (e.g. Token-2022) threaded correctly in both build and verify paths.
35. Frozen / delegated / foreign-close-authority accounts detected and filtered.
36. Signature captured before awaiting confirmation (never lost on timeout).
37. Transaction size under chain limit (e.g. 1232 bytes on Solana).

### C. Data Flow / Types
38. Schema validation at every boundary (request, response, message, persisted row).
39. No `any` in money / identity / security-adjacent code paths.
40. No `as Type` unchecked assertions on values from the network.
41. JSON numbers explicitly parsed to BigInt when precision matters; range-checked.
42. Timestamps have explicit timezone or UTC convention documented.
43. API response types match runtime shapes (Zod / Pydantic / etc. runtime schema).
44. Frontend request shape matches backend expected shape (contract not `any`-shaped).

### D. Error Paths
45. No empty catch blocks.
46. No `console.log(e)`-only catches with no recovery or re-throw.
47. `unknown` type in catch; error narrowed before property access.
48. User-facing error messages don't leak internal details (paths, types, stack frames).
49. Async route handlers have top-level try/catch.
50. Known error codes have user-readable translations.
51. User-rejected flows (e.g. wallet rejection) distinguished from network / server failures.
52. Retry logic bounded: max attempts, backoff, jitter, total timeout.
53. Retries only on idempotent operations.
54. Long-running flows (mobile signing, large uploads) have user-facing timeout + escape hatch.

### E. Concurrency / Idempotency
55. No shared mutable per-user state in serverless handlers.
56. Connection singletons safe under concurrent-request reuse.
57. Queue / rate-limiter semantics correct under concurrent awaits.
58. DB transactions scoped to single function; no leaked transaction across awaits.
59. Double-submit protection on any state-mutating operation.
60. Duplicate requests / signatures handled idempotently.
61. Client timers / intervals / subscriptions cleared in cleanup (React `useEffect`, listener `off`, etc.).
62. `AbortController` (or equivalent) on fetches that outlive the caller.

### F. State
63. Enumerated state transitions — no dead-end states requiring manual intervention.
64. UI state matches server state after a mutation (no stale reads).
65. Auth / wallet-connected state re-verified at every write site.
66. Selection set is immutable between user confirmation and server submission.
67. Partial-failure aggregates are reported truthfully (not as "success" when a subset failed).

### G. UI / UX
68. Mutation-triggering buttons disabled during in-flight requests.
69. Every data view has loading / error / empty / success states.
70. Error toasts don't leak internals.
71. Confirmation screens show signature / receipt / amount / fee / net.
72. UI reflects actual on-chain / backend outcome, not optimistic pre-submit state.
73. Mobile signing has visible fallback + escape hatch.
74. No hydration mismatches (SSR vs CSR divergence).
75. Form validation messages are specific (not "invalid input").
76. Fee / amount consistent from pre-action UI → server calc → instruction builder → verifier → final display.
77. Post-action display shows actual received amount, not estimate.
78. Network / environment switches don't leave the UI lying about state.

### H. Observability
79. Structured JSON logs with a trace / correlation ID.
80. Money / critical ops log: actor, action, amount, fee, outcome, signature.
81. Errors logged with stack + context + correlation ID.
82. No `console.log` leftover in production paths (or clearly gated).
83. No secrets / private keys in logs.
84. No full signed-tx base64 in logs (leaks structure to log aggregator).
85. Alerts configured for: treasury-not-set, RPC timeouts, pool exhaustion, error-rate spikes.

### I. Dependencies
86. Lockfile committed and used in build.
87. No untrusted install-time scripts (postinstall etc.) from third-party deps.
88. `npm audit` / equivalent clean at high / critical.
89. No abandoned dependencies (check last-publish, open-issue trend).
90. Every imported package actually exists at the pinned version (hallucination check).
91. No naming-variant hallucinations (e.g. `shadcn` vs `shadcn/ui`).
92. No scope mismatches (e.g. `radix-ui` vs `@radix-ui/*`).
93. Framework / runtime version checked against current known-bug list in its docs.
94. No two packages for the same capability.
95. Money-path / security-path dependencies pinned to exact versions.

### J. Architecture
96. Deep modules (maximize capability, minimize interface) — per Ousterhout.
97. No god files (>500 LOC / >10 exports) without justification.
98. Single source of truth for fee calculation.
99. Single source of truth for critical instruction / command building.
100. No circular imports.
101. No premature abstractions (no generics / layers for a single caller).
102. Business invariants documented adjacent to their enforcement site.

### K. AI-Slop Indicators (also see Appendix B)
103. No `TODO` / `FIXME` / `replace with` / `placeholder` comments in production paths.
104. No no-op assignments (e.g. declare, assign, return on the next line with no transform).
105. No trampoline functions (1:1 wrappers around a single callee).
106. No catch blocks that replace the underlying error with a generic message that loses context.
107. No generically-named default exports (`default` / `Component` / `fn`).
108. No commented-out code blocks.
109. No duplicated helpers across files doing the same work.

### L. Framework Correctness (Next.js / React examples — generalize for your framework)
110. Client / server boundary markers applied correctly at leaves only.
    - *Next.js:* `'use client'` on leaves, not cascaded.
111. No request-scoped APIs inside cached scopes.
    - *Next.js:* No `cookies()` / `headers()` inside `'use cache'`.
112. Current idiom used, not the previous version's.
    - *Next.js 16:* `use cache` / `cacheTag` / `cacheLife`, not `unstable_cache`.
113. Cache-invalidation primitives chosen intentionally.
    - *Next.js:* `revalidateTag` (stale-while-revalidate) vs `updateTag` (immediate).
114. Suspense / error boundaries wrap from outside, not root with empty fallback.
115. Server-side action handlers verify auth inside each one (no implicit gate).
116. Server-side action handlers validate inputs (treat as public POST).
117. No secret string literals in server-rendered components.
118. Exhaustive-deps / equivalent lint rule enabled with no silent disables.
119. No `useEffect` for pure derivations that should be computed at render.
120. Cleanup functions present for every effect with a side effect.
121. Error boundaries fall back to something meaningful, not a blank screen.
122. No config relaxations (`ignoreBuildErrors`, `ignoreLint`, disabled type checks).
123. Middleware / proxy logic verified against framework docs (not hallucinated).

### M. Database
124. Connection pooler used in serverless paths.
    - *Neon / Vercel:* `-pooler` suffix.
125. Per-request connection lifecycle in edge / serverless; no persistent pool.
126. Write operations in explicit transactions where atomicity matters.
127. Isolation level explicit where it matters (Read Committed vs Serializable).
128. Parameterized queries only. No string interpolation into SQL.
129. Reversible migrations or documented forward-only policy.
130. Indexes on every hot-path `WHERE` column.
131. No N+1 patterns in list endpoints.
132. Schema matches what code writes (column names, types, nullability).

### N. Third-Party Integration
133. RPC / API URLs from env, not hardcoded in client bundles.
134. Multi-provider fallback or documented single-provider risk.
135. Rate-limit side-effects awaited (e.g. `ctx.waitUntil(ratelimit.limit(id).pending)`).
136. Webhooks verify HMAC / secret.
137. Webhooks idempotent on event ID.
138. External API responses parsed / validated before use.
139. API keys never in client bundle.

### O. Performance
140. No synchronous CPU-heavy work on edge runtimes.
141. `maxDuration` / equivalent timeout explicit per route where it matters.
142. Cache headers correct for the data's freshness requirement.
143. No client-side N-request storms on render (no `useEffect` + fetch in a list).
144. Batch sizes optimized for the platform's transaction / request size limit.

### P. Correctness-Adjacent Hygiene
145. No unsafe-HTML injection with user content.
146. No runtime code evaluation of untrusted input.
147. No secrets in string literals (use env).
148. CORS configuration is intentional.
149. `.env` and equivalents in `.gitignore`.
150. No secrets committed to git history.

### Q. Testing Integrity
151. Tests validate specification, not implementation output.
152. Absence of tests for critical paths is flagged as a correctness risk.
153. Golden fixtures exist for critical serialized outputs (e.g. transaction byte builders).

### R. Documentation / Contract Drift
154. README matches actual behavior.
155. Design docs match implementation.
156. Code comments match code.
157. Security / trust / marketing-page claims match implementation.
158. Patch notes / changelog match commit history.

---

## Appendix B — 25 AI-Slop Smells (highest-signal patterns)

Ordered by signal strength. Grep-friendly where possible.

1. **Fabricated API calls** — imports don't exist in the installed version. Run `npm ls <pkg>` / equivalent for every unusual import.
2. **`toBeDefined()` as only assertion** — vacuous test, passes for any non-null return.
3. **Test values derived from implementation output** — neither encodes intent.
4. **Empty catch blocks** / `catch (e) { console.log(e) }` with no recovery.
5. **Phantom guards** — `if (arr) { arr.forEach(...) }` after `arr = []` two lines up.
6. **Trampoline functions** — `function close(x) { return doClose(x); }`.
7. **Copy-paste drift** — near-identical blocks with subtle divergence, bugs in only one.
8. **God files** — 500+ LOC with decorative section-banner comments.
9. **Redundant defensive checks after type narrowing** — nullish check after TS non-null narrowing.
10. **Unused parameters** on handler / callback signatures.
11. **Mock / fixture leakage** — hardcoded dev-mode fake data in production paths.
12. **Over-abstracted generics** for single consumers.
13. **`Number(bigint)` or `Number(largeString)`** anywhere in a money path — precision loss above 9×10^15.
14. **Address / pubkey compared with `===`** — reference equality, not byte equality.
15. **Catch-and-log-then-return-default** for money / critical operations — silent failure surface.
16. **Unhandled promise in `forEach`** — `array.forEach(async x => ...)` swallows rejections.
17. **Stale-closure timer callbacks** — intervals / timeouts that capture initial state forever.
18. **`any` in the middle of a money / auth path** — erases all downstream typing.
19. **Runtime schemas that don't match actual runtime payloads** — written from memory, not verified against a real response.
20. **Rounding direction inconsistent across files** — `Math.round` here, `Math.floor` there, on the same value.
21. **Fee math as floating-point `%`** — `amount * 0.05` instead of integer bps arithmetic.
22. **Two helper files doing the same work** with divergent implementations.
23. **"TODO: handle error" comments** in production paths.
24. **`skipPreflight: true`** with no simulation, in chain code.
25. **Hardcoded RPC / API URL** adjacent to an env-read of the same value — drift vector.

### Meta-smell
Gap between **presentation polish** (clean naming, thorough comments, professional prose) and **substantive correctness** (missing load-bearing invariant, fabricated edge case, broken happy path). The more polished the surface, the harder you should look for the missing invariant. AI-generated code is disproportionately surface-polished.

---

## Appendix C — Running the Skill (mental walkthrough)

### Example 1 — React dashboard (no money, no chain)
- Phase 0 activates: always-active auditors + Contract Matcher + Framework Convention Inspector + Observability Auditor.
- Phase 2 heavy in Sections C (Data flow), F (State), G (UI), L (Framework).
- Phase 4 focuses on fabricated imports, stale closures, phantom guards, test-implementation coupling.
- Sections A, B, M, N mostly N/A.

### Example 2 — Python CLI
- Phase 0 activates: always-active auditors + CLI / Script Reality-Checker + Error-Path Auditor (amplified) + Dependency Archaeologist.
- Phase 2 focuses on Sections D (Error paths), I (Dependencies), K (Slop indicators), P (Hygiene), R (Docs).
- Phase 4 hits: fabricated imports (PyPI version drift), empty excepts, trampolines, hardcoded fixtures.
- Sections A, B, G, L, M mostly N/A.

### Example 3 — Solana dApp
- Phase 0 activates: always-active auditors + Money-Math + Blockchain Reality-Checker + Mobile Reality-Checker + Concurrency + Framework + DB + Observability.
- Phase 2 touches nearly every section; A and B are dense.
- Phase 4 hits: `Number(bigint)`, `===` on pubkeys, `skipPreflight: true`, fabricated program IDs, stale blockhash handling.
- Phase 3 silent-success filter: "Can the user sign and get less/nothing?" is the load-bearing question.

---

## Appendix D — Development Plan

**Session 1 (this session):** Core skill file + README.

**Session 2:** Validate by running `/slopcheck` on a second project in a different stack. Refine the auditor library based on what actually came up. Add example findings.

**Session 3:** Open-source release — public repo, install instructions, demo walkthrough, issue templates.

---

## Appendix E — Exit Protocol

When `/slopcheck` completes a full run:

1. Report rendered in-conversation.
2. `.slopcheck/` optionally written if user approves.
3. Final line of the run: *"Next step: run `/fortress` for security-side audit, then triage findings in severity order."*

`/slopcheck` never ships fixes. Every fix is a separate, user-approved change.

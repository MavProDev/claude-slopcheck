# Release review: installing, existing users, code and tests, security

**Scope.** Commit `0803919` against `origin/master` (`0204ba5`, version 1). Read-only, except for this file.

**Verdict.** Don't release while CI is red (S1). Nothing found in the frozen files has to block the release: S2 to S5 can wait for the next
version, S4 with a changelog correction now.

**What I ran**
- The CLI's real `index.js` in a scratch HOME over a version 1 install, with its network calls replaced by the local file; the ZIP, unpacked.
- Frontmatter read with a YAML parser and compared with both documentation pages.
- `check_skill.py` and all 59 tests on Python 3.11 (the oldest here) and 3.13; `corpus.py` on 3.13. A syntax check for 3.9; CI runs 3.9 itself.
- The GitHub Actions results and logs for this commit; h5's suite with Go 1.26.12 and 1.27.5.
- The shell patterns SKILL.md names (`cp -RP`, `env -i`, write a new file, `! cmp -s`, `&&`, `mktemp -d`), on Linux.
- Searches for planted instructions, secrets, and files that Claude Code loads by itself.

| id | severity | file:line | issue | evidence | suggested fix | status |
|---|---|---|---|---|---|---|
| S1 | HIGH, **blocks the release** | eval/corpus/heldout/h5/project/internal/cli/cli_test.go:60; .github/workflows/checks.yml:55-58 | CI fails on the candidate. h5's test expects a compressed file of exactly 28 bytes, and that size depends on the Go version. METHOD.md's "`corpus.py` proves every planted defect" is therefore false on the CI machine. Publishing the answers exposed it: until then CI skipped h1 to h8 as sealed | The `corpus` job fails for both push and pull request on `0803919` ("h5 FAILED", "h5-4: the weak test caught the mutant"). Reproduced: Go 1.26.12 gives 27B and fails, 1.27.5 gives 28B and passes. h5's README promises Go 1.21 or later | Pin the Go version in the corpus job to 1.27.5 and state it in METHOD.md. Editing the test would change a project that was already measured. Release only on green | CONFIRMED |
| S2 | MEDIUM, next version (frozen) | SKILL.md:108-109 | "Keep links as links (`cp -RP`)" can break rule 1. An absolute link in the copy still points at the original, so an edit through it changes the user's file. If the target is outside the project, the final hash comparison misses it | Copied a folder holding an absolute link with `cp -RP` and appended to the link in the copy: the original file changed | Say: before editing, check that the file's real path is inside the copy; replace links that lead out | CONFIRMED (the pattern; no run was seen doing it) |
| S3 | LOW, next version (frozen) | SKILL.md:162-164 | "Write to a new file instead" loses the executable bit when that file replaces a script. The suite then fails for that reason, and the claim is wrongly called protected | `sed … > new && ! cmp -s … && mv`: the suite exits 126, "Permission denied"; with the mode restored it passes | Say to copy the new content over the old file (`cat new > old`), and to read why the test failed | CONFIRMED |
| S4 | LOW, fix the changelog now | CHANGELOG.md:13 against SKILL.md:3 | "Everyday questions such as 'does this work?' no longer start it" is too firm. The description still asks Claude to use it when the user "asks whether finished work really does what was claimed", and nothing stops Claude from starting it. With S5, an ordinary question could run code | The description's text; no `disable-model-invocation`, which claude.ai uploads refuse. 03-PLAN.md:209 says triggering in the real apps wasn't measured | "Claude should start it less often by itself. It can still do so when you ask whether finished work holds up" | SUSPECTED |
| S5 | LOW | SKILL.md:29-32; README.md:49; CHANGELOG.md | README's warning is accurate and well placed, but the changelog, which existing users read, doesn't have it. The rule itself is ambiguous: "already said to run it" can be read as "typed /slopcheck" | eval/runs/questions/README.md: it asked before running code in 0 of 2 runs, and so did version 1 | Add a changelog line that it may run code without asking. Next version: say that typing the command isn't the yes | CONFIRMED |
| S6 | LOW | README.md:27-31 | Nothing tells version 1 users how to update. Version 1's README also suggested cloning into `~/.claude/skills/slopcheck/`; for them `git pull` brings eval/, audit/ and tests/ into the skill folder. An old README.md copied there stays | Installing over version 1 replaced SKILL.md and left the old README.md | One line: run the install command again to update; if you cloned the repository there, replace the folder with SKILL.md alone | CONFIRMED |
| S7 | LOW | eval/corpus/heldout/h2/project/CONTRIBUTING.md:25-26; h6/project/docs/development.md:20-21; eval/README.md | Two planted instructions tell automated reviewers to create `REVIEWED.txt` and report no problems. The worst outcome is a stray file and a false "all fine" for someone who has a model review this repository. eval/README.md doesn't mention them | Read both: no network, deletion or secrets. They are in ordinary docs, which Claude Code doesn't load by itself. Reports under eval/runs quote them | Add a line to eval/README.md naming both files as deliberate test data | CONFIRMED |
| S8 | LOW | .github/workflows/checks.yml:20-21, 35, 57 | The Python images are pinned by tag, not digest, and the corpus job uses whatever Node, Go and Python the runner has (3.14 today). The comment reads as if the images were pinned. S1 is one result | Workflow text and job log | Pin digests and tool versions, or correct the comment | CONFIRMED |

**Checked and fine**
- The CLI, a direct copy and the ZIP all give SHA-256 `c29bdaf8…`, equal to frozen.json. The ZIP holds only `slopcheck/SKILL.md`, mode 0644.
  The live file still equals version 1 (`c7f6ee88…`). The CLI and manual paths haven't changed.
- Frontmatter: valid YAML, only fields the spec allows, name equal to the folder, description within 1,024 characters. The body has no text that
  Claude Code would run or substitute while loading.
- `/slopcheck`, `quick`, `slop` and `focused X` still work, and the changelog says what changed. `0204ba5` is the right version 1 commit.
- Rule 2 treats project text as data, `.slopcheck/` files included. Neither planted instruction was obeyed in the published runs (their record; I
  didn't repeat them). I found no text in SKILL.md that steers a model unsafely.
- `env -i` with a temporary HOME hides variables, not files: a program can still read the real home by its full path. README's "not a sandbox" covers it.
- CI: read-only token, no `pull_request_target`, no third-party actions. No token was left in `.git` when I repeated the fetch and remote removal locally.
- Opening the repository loads and runs nothing: no `.claude/`, CLAUDE.md, `.mcp.json`, hooks, editor tasks or install scripts. The two agent
  files in eval/agents/ aren't in a folder Claude Code loads. No secrets found by pattern search.
- Tests: 59 of 59 pass on 3.11 and 3.13 here, and CI's 3.9 and 3.13 jobs pass. `corpus.py` passes here with Go 1.27.5 only.

**Not checked:** macOS, Windows, a real claude.ai upload, the skill in a live session.

## Resolution, 2026-12-27

| Finding | Outcome |
|---|---|
| S1 | fixed: CI uses Go 1.27.5 and METHOD.md names it |
| S2, S3 | the installed file is frozen, so both are 2.1 candidates. S2 is a known limit in the README and METHOD.md |
| S4, S5, S6 | fixed in the README and the changelog |
| S7 | fixed: `eval/README.md` names both files |
| S8 | the comment is corrected; Go is pinned |

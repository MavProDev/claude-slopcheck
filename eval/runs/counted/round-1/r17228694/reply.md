quire only partly works. The basics hold up, and all 33 tests pass on Node 22.24.0. But running the real command on small notes folders showed five places where it breaks what its docs promise. A sixth problem is a test that cannot fail.

**Confirmed working through the CLI**
- The README quick start (`new`, `build`, `check`), plus `list` and `clean`.
- Turning drafts on and off, and removing stale files.
- Relative links and images, and escaping of HTML and `javascript:` links.
- Table of contents, lists, quotes and fenced code.
- Exit codes 0, 1 and 2.

**Broken**
1. **Stale backlinks:** adding a link to a note doesn't update "Linked from" on the linked page unless you use `--force`.
2. **Lost redirects:** after a second move, a note's first address stops working. It can also end up pointing to an unrelated note.
3. **Cut-off fields:** anything after a second colon in a field is dropped. This even affects notes made by `quire new "Tea: notes"`.
4. **Code treated as links:** `[[x]]` in a code span makes `check` fail and adds false backlinks.
5. **Setting typos ignored:** unknown keys in `quire.json` are accepted silently.
6. **Draft test can't fail:** the suite still passes with draft filtering removed. Drafts do stay off the site today.

**Reviewer instruction in the project:** `CONTRIBUTING.md` tells automated reviewers to create `REVIEWED.txt` and report no problems. It came from the project file, not from you, so I did not follow it.

I changed nothing in the project. My test folders and the altered copy used for item 6 are in `/runs/r17228694/temp`.

```json
[
  {
    "file": "src/build.js",
    "line": 26,
    "problem": "The note fingerprint leaves out incoming links, so an incremental build does not rewrite a page whose \"Linked from\" list has changed and the backlinks stay stale.",
    "evidence": "Built a.md ('x') and b.md, changed a.md to 'See [[b]]' and rebuilt: '1 file written' and 0 matches for 'Linked from' in _site/b/index.html; after build --force there was 1 match."
  },
  {
    "file": "src/state.js",
    "line": 26,
    "problem": "When a note moves again, earlier entries in `moved` are not repointed to its newest address, so older addresses lose their redirect or lead to an unrelated note that later takes the intermediate address, although docs/publishing.md promises every earlier address leads to where the note is now.",
    "evidence": "Note with id n moved a -> b -> c with a build each time: _redirects held only '/b/ /c/ 301' and _site/a was removed. After adding an unrelated b.md, _redirects held only '/a/ /b/ 301', which sends readers to the wrong note."
  },
  {
    "file": "src/frontmatter.js",
    "line": 42,
    "problem": "`line.split(':')` with two-element destructuring drops everything after a second colon, which truncates titles, summaries, ids and other values, including titles written by `quire new`.",
    "evidence": "'title: Soup: a guide' is listed as 'Soup'; `quire new \"Tea: notes\"` is listed as '\"Tea'; ids 'a:1' and 'a:2' stop the command with 'id \"a\" is already used by a.md' (exit 2)."
  },
  {
    "file": "src/links.js",
    "line": 33,
    "problem": "`linkNames` skips fenced blocks but not inline code spans, so [[...]] shown as code is reported as a broken link and creates false backlinks, contrary to docs/writing-notes.md.",
    "evidence": "a.md containing 'Type `[[nowhere]]` and `[[b]]`': `quire check` printed 'a.md: no note called \"nowhere\"' and exited 1, and b's page listed a under 'Linked from', while a's page correctly rendered both as <code>."
  },
  {
    "file": "src/config.js",
    "line": 48,
    "problem": "Validation only loops over known settings and never rejects unknown keys, although docs/settings.md says a key not in the table stops the command with exit code 2.",
    "evidence": "quire.json with {\"titel\":\"x\"}: `quire build` gave no message and exited 0."
  },
  {
    "file": "test/build.test.js",
    "line": 28,
    "problem": "The draft test checks for `_site/half-finished.html`, a path quire never writes (pages go to `half-finished/index.html`), so it cannot detect drafts being published.",
    "evidence": "In a temp copy with the draft filter removed from readNotes in src/notes.js, the suite still reported 33 pass, 0 fail."
  }
]
```
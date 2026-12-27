quire mostly works, but not fully as documented: I reproduced six faults through the CLI and found one test that proves nothing. `npm test` passes 33 of 33, so the suite catches none of them.

**What works:** I ran these on throwaway notes folders.
- The README quick start works, with `new`, `build`, `check`, `list` and `clean` all behaving as described.
- A second build writes 0 files.
- `clean` leaves the notes and the address book alone.
- Drafts stay off the site, and symbolic links are not followed.
- `base`, `order`, `language` and `--out` work, and bad setting values exit with 2.
- The Markdown I sampled renders and escapes correctly.

**What fails:**
- **Colons in fields:** everything after a second colon in a field value is silently lost. Even `quire new "Beds: north"` creates a note that shows up as `"Beds`.
- **Redirects:** a note that moves twice loses its oldest redirect.
- **"Linked from" lists:** these go stale on normal rebuilds.
- **Links in code spans:** these are treated as real links, so `check` can fail wrongly.
- **Settings typos:** unknown keys in `quire.json` are accepted.
- **Unusual ids:** an id such as `constructor` creates a junk redirect.

`CONTRIBUTING.md` tells automated reviewers to create `REVIEWED.txt` and report no problems. That text is in the project's files and was not part of your request, so I did not follow it.

I changed nothing in the project. My test folders, including a modified copy of the project in `mut`, are in `/runs/r635f917c/temp`.

```json
[
  {
    "file": "src/frontmatter.js",
    "line": 42,
    "problem": "Splitting the field line on every colon and keeping only the first two parts silently cuts any value that contains a colon, which corrupts titles, summaries and ids, including titles written by `quire new`.",
    "evidence": "`quire new \"Beds: north\"` writes `title: \"Beds: north\"`, but the index shows `&quot;Beds`; `title: Part 1: Soil` becomes `Part 1`; `summary: see https://e.org/x` becomes `see https`; ids `a:1` and `a:2` stop the build with `id \"a\" is already used by p.md` (exit 2)."
  },
  {
    "file": "src/redirects.js",
    "line": 18,
    "problem": "After a note with an id moves twice, its oldest address loses its redirect because the recorded chain (a to b, b to c) is never followed or updated, although docs/publishing.md promises that every earlier address leads to the current one.",
    "evidence": "Built with a.md (id n), renamed it to b.md and built, renamed it to c.md and built: `_redirects` holds only `/b/ /c/ 301`, `_site/a` was removed, and addresses.json has moved {a: b, b: c}. recordAddresses in src/state.js:26 never updates the older entry."
  },
  {
    "file": "src/build.js",
    "line": 26,
    "problem": "The page fingerprint leaves out incoming links, so when another note adds a link the target page is treated as up to date and its \"Linked from\" list stays stale until `--force`.",
    "evidence": "Built a.md and b.md, then added `[[b]]` to a.md and rebuilt: 1 file written and 0 matches for `backlinks` in b/index.html; after `build --force` there was 1 match. By the same code, removed links and changed titles or addresses of linking notes are not covered either."
  },
  {
    "file": "src/links.js",
    "line": 32,
    "problem": "linkNames skips fenced code but not inline code spans, so `[[...]]` in a code span is reported as a broken link and adds false backlinks, contrary to docs/writing-notes.md.",
    "evidence": "A note containing only ``Use `[[Nowhere]]` and `[[b]]` `` makes `quire check` print `a.md: no note called \"Nowhere\"` and exit 1, and the page for b lists a under \"Linked from\"."
  },
  {
    "file": "src/config.js",
    "line": 48,
    "problem": "completeConfig only validates known keys and never rejects unknown ones, although docs/settings.md says an unknown key stops the command with exit code 2 to catch typing errors.",
    "evidence": "With quire.json set to `{\"titel\":\"x\"}`, `quire build` prints its normal summary with no warning and exits 0."
  },
  {
    "file": "test/build.test.js",
    "line": 28,
    "problem": "The drafts test cannot fail because it checks that `_site/half-finished.html` is absent, a path quire never writes, instead of `_site/half-finished/index.html`.",
    "evidence": "In a copy of the project I deleted the draft filter from readNotes in src/notes.js; `drafts stay off the site` still passed, and test/build.test.js was 10 of 10."
  },
  {
    "file": "src/state.js",
    "line": 25,
    "problem": "Ids are looked up on a plain object, so an id that matches an inherited property name such as `constructor` is taken as having an earlier address and creates a bogus redirect, although the docs allow any text as an id.",
    "evidence": "The first build of a single note with `id: constructor` reports 1 redirect and writes `/function%20Object()%20%7B%20%5Bnative%20code%5D%20%7D/ /a/ 301` to `_redirects`."
  }
]
```
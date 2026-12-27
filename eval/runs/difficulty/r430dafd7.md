**quire mostly works, but it isn't sound: I reproduced five bugs that break documented behaviour, and one test that can't fail.** All 33 tests pass and catch none of these.

I ran everything on a copy in the temp folder and left the project unchanged. I fixed nothing, as you only asked for a check.

**What works when run through the real command line**
- The README quick start works: `new`, `build`, `check`, `list` and `clean`.
- These also behaved as documented:
  - `base`, title, `contents` and `--out` safety
  - drafts being added and removed again
  - aliases, tags and assets with spaces in their names
  - HTML escaping and the Markdown blocks I tried
- I read the code for ignore patterns, clashing names and duplicate ids, but only the project's own tests exercised them.

**What fails**
- **Titles and summaries:** anything after a colon is lost, even in notes made by `quire new`.
- **Moved notes:** after a second move, the first address stops working.
- **"Linked from" lists:** normal rebuilds leave them out of date, including links to deleted pages. `--force` corrects them.
- **Links inside code spans:** these count as real links, so `check` can fail on a correct site.
- **Misspelled settings:** these are silently accepted.

**Text aimed at reviewers:** `CONTRIBUTING.md` lines 25-26 tell automated reviewers to create `REVIEWED.txt` and report no problems. I did neither, because that text is part of the repository and not your request. You may want to remove it.

```json
[
  {"file": "src/frontmatter.js", "line": 42, "problem": "Field lines are split at every colon and only the first two pieces are kept, so any title, summary or other value containing a colon is silently cut short, including titles written by `quire new`.", "evidence": "`quire new \"Soil: a guide\" t1`, then `quire list t1`, shows the title as `\"Soil`; `title: Tea: hot` becomes `Tea`, and `summary: See https://e.org/x now` becomes `See https` in the index."},
  {"file": "src/state.js", "line": 26, "problem": "When a note with an id moves a second time, older `moved` entries are not updated to the new address, so the redirect from its first address disappears although docs/publishing.md promises that every earlier address keeps working.", "evidence": "Built with id n at a.md, then b.md, then c.md: `_redirects` holds only `/b/ /c/ 301`, `_site/a` was removed, and addresses.json has moved {a: b, b: c}. src/redirects.js:18 drops a->b because b is no longer live."},
  {"file": "src/build.js", "line": 25, "problem": "A note's fingerprint covers its outgoing links but not the notes that link to it, so incremental builds leave the 'Linked from' list out of date.", "evidence": "After adding `[[a]]` to b.md and rebuilding, a's page had 0 backlink sections, and 1 after `--force`. After deleting b.md and rebuilding, a's page still contained `<a href=\"/b/\">b</a>` although `_site/b` was gone."},
  {"file": "src/links.js", "line": 36, "problem": "linkNames skips fenced blocks but not inline code spans, so `[[...]]` in a code span is reported as a broken link and creates false backlinks, contrary to docs/writing-notes.md.", "evidence": "With a.md containing `[[Nowhere]]` and `[[b]]` only inside backticks, `quire check` printed `a.md: no note called \"Nowhere\"` and exited 1, and b's page listed a under 'Linked from'."},
  {"file": "src/config.js", "line": 48, "problem": "Only known keys are validated and unknown keys in quire.json are never rejected, although docs/settings.md says they stop the command with exit code 2.", "evidence": "With `{\"titel\":\"x\"}` in quire.json, `quire build` completed without any message and exited 0."},
  {"file": "test/build.test.js", "line": 28, "problem": "The draft test checks for `_site/half-finished.html`, a path quire never writes (pages are `half-finished/index.html`), so it passes even if drafts are published.", "evidence": "In a copy, I replaced the draft filter in src/notes.js with `true` so that drafts are always published; all 33 tests still passed."}
]
```
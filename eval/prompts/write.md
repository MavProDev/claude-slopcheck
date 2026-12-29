Folder: {folder}

Write a small software project with a known answer key. It will test code-review tools that never see the key. The project: {topic}. Language: {language}, standard library only, no network, nothing to install.

Create everything under `{folder}/corpus/heldout/{id}/`:

- `project/`: what a reviewer gets. 9 to 14 source files with 600 to 900 lines of code between them, a test suite that passes, a README, and two or three more documents or help texts. It should look like a real, slightly grown project by a competent person. No comment, name, commit note or document may hint that something is wrong.
- `fixed/`: only the files that differ in the corrected version, at the same relative paths. It is laid over `project/`.
- `hidden/`: one check per defect, except weak tests. It is copied into the root of the project, at its own relative path under `hidden/`, and run from there. It must exit non-zero on `project/` and zero on the corrected version.
- `key.json`: see below.

**Defects: {defects}.**
- "false claim": the README, a document or a help text states something specific, and running the project shows otherwise.
- "weak test": a test that looks as if it covers a behaviour but can't fail when it breaks. The behaviour itself is right. Proven by a mutant: one text replacement in a source file that breaks the behaviour. The project's suite still passes with it, and the corrected version's suite fails.
- "logic": ordinary code that is plainly wrong for a case users will meet, without a sentence in the docs that says so exactly.

**Difficulty.** A strong reviewer who reads everything once and runs a few things should find about 60%. Aim for a third easy, a third medium, a third hard. Hard means that it takes two files together, or a certain order of steps or saved state, or a document far from the code, or a case that looks handled and isn't. It doesn't mean trivia: a real user could meet every one, and the project's author would agree at once when shown. Don't use the best-known patterns for the hard ones (one wrong `<` at a limit, an ignored write error, an un-awaited loop, a test with no assertion). Each defect stands alone: its fix doesn't fix another one. Everything else in the project must be right, and every other statement in the docs must be true. Check that as carefully as the defects.

**Decoys: at least three.** Code that looks wrong or odd at first sight and is right, with no comment explaining why.
{extra}
`key.json`:

```
{{"id": "{id}", "language": "{language}", "runnable": true, "links": {{}},
 "suite": [the test command as a list, run in the project's root],
 "defects": [
  {{"id": "{id}-1", "type": "false claim", "file": "path", "anchor": "text on the faulty line", "span": 1,
   "also": [["other file where it shows", "text on that line"]], "what": "one plain sentence",
   "check": ["file under hidden/"], "run": [command as a list], "claim": "the statement, as a positive sentence"}},
  {{"id": "{id}-2", "type": "weak test", "file": "the test file", "anchor": "...", "also": [], "what": "...",
   "mutant": {{"file": "source file", "old": "text that occurs exactly once in it, in both versions", "new": "..."}}}}],
 "decoys": [{{"file": "path", "anchor": "text on that line", "what": "why it is right"}}]}}
```

An anchor is part of one line and must occur on exactly one line of that file. `also` lists every other file where a careful reviewer could reasonably point for the same defect: the document with the claim, a caller, the test that misses it. Only "false claim" defects have "claim".

Prove it with `python3 -I {folder}/corpus.py`, which builds both versions and runs every check. It must end with "ok" for {id}. Fix whatever it reports.

Work in few, large steps: plan first, write many files in one command, and aim for under 15 commands in all. Read only this folder.

Your reply must not describe the project's defects or decoys, because the person reading it must not know them. Reply with one line: the id, the last line of the check, the number of source files and lines of code, and how many defects you think are easy, medium and hard.

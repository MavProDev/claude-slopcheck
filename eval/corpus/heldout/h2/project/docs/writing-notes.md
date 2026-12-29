# Writing notes

A note is a file that ends in `.md`. It can start with fields between two
lines of three hyphens:

```
---
title: Tomato plants
date: 2024-05-12
tags: garden, food
summary: What grew and what did not
---

They like the south wall. See [[Watering]].
```

| Field | Meaning |
| --- | --- |
| `title` | shown on the page and in the index |
| `date` | a day written as `2024-05-12`; anything else is an error |
| `tags` | a list; tags are lower-cased and spaces in them become hyphens |
| `summary` | a line for the index |
| `draft` | `true` keeps the note off the site unless you use `--drafts` |
| `aliases` | a list of other addresses that lead to this note |
| `id` | a name that stays the same when the file moves |

All are optional, and other fields are ignored. A list is written with commas,
with or without square brackets around it. Values, and items of a list, can be
put in quotes. Lines
that start with `#` are comments.

Without a `title`, a first line such as `# Tomato plants` is the title and is
not repeated in the text. Without that, it is the file name. A title is plain
text: Markdown in it is shown as typed.

## Links

`[[Watering]]` links to another note and `[[Watering|how to water]]` gives the
link its own text. The name can be the path of the note without `.md`, its file
name without `.md`, or its title, tried in that order. Capitals don't matter.
If several notes fit, the first in the order of their paths is used, so write
the path when a name is not unique.

A page ends with the notes that link to it. Links from a note to itself are
not listed there.

A link to a note that does not exist is shown as marked text, and so is a link
to a draft while drafts are left out.

Double brackets in a code span or a fenced block are not links. They are shown
as typed, `quire check` passes over them, and they add nothing to the list of
notes that link to a page.

Other links and images are written `[text](target)` and `![text](target)`. A
target without a leading `/` is a file next to the note. Spaces in it are
written `%20`. Use double brackets for notes: a target that ends in `.md` leads
nowhere, as notes are not copied to the site. Links to schemes other than `http`, `https`, `mailto` and `tel`
are shown as plain text.

## Markdown

quire reads a small part of Markdown:

- headings with one to six `#`
- paragraphs, quotes with `>` and rules of three or more `-` or `*`
- lists with `-`, `*` or numbers; they can't be nested, and a line indented by
  two spaces or more carries on the item above it
- fenced code with three backticks at the start of a line, outside lists and
  quotes
- `**strong**`, `*emphasis*` and code spans, each within one line

HTML is shown as text. Headings get an id made from their text, with a number
added when it occurs more than once, so `#second-heading` works in a URL.

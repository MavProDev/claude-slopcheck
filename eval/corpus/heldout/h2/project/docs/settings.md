# Settings

Settings are read from `quire.json` in the notes folder. The file is optional,
and so is every key in it.

```json
{
  "title": "Garden notes",
  "base": "/garden/",
  "ignore": ["*.tmp", "archive/old"]
}
```

| Key | Default | Meaning |
| --- | --- | --- |
| `title` | `"Notes"` | the name of the site, at the top of the index |
| `base` | `"/"` | the path of the site on its host; a missing final `/` is added |
| `out` | `"_site"` | the output folder, relative to the notes folder |
| `language` | `"en"` | the language code of the pages |
| `order` | `"date"` | the order of the index: `"date"` or `"title"` |
| `contents` | `3` | the number of headings from which a page gets a table of contents; `0` for never |
| `ignore` | `[]` | files and folders to leave out |

A value of the wrong kind stops the command with exit code 2 and a message
that names the key. So does a key that is not in this table, which catches
typing errors.

`--out` on the command line goes before `out`, and is relative to the current
folder. The output folder can't be the notes folder or a folder around it.

## Order of the index

With `"date"` the newest note comes first and notes without a date come last.
Notes of the same day are in the order of their titles. The lists for each tag,
further down the index, use the same order.

## Table of contents

Only headings of the second and third level count, and only they are listed.

## Ignore patterns

`*` stands for any characters except `/`. A pattern with a `/` is compared with
the path from the notes folder, one without is compared with the name alone. A
folder that matches is left out with everything in it.

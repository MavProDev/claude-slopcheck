# quire

Turns a folder of Markdown notes into a small web site: one page for each
note, `[[links]]` between them, a list of the notes that link to each page, an
index, and redirects for addresses that have changed. It needs Node 22 or
later and nothing else.

## Quick start

```
$ mkdir notes
$ node bin/quire.js new "Tomato plants" notes --in garden
$ node bin/quire.js build notes
$ node bin/quire.js check notes
```

The site is written to `notes/_site`. Use `--out DIR` or the `out` setting to
put it elsewhere. Open it through a web server: links start with `/`.

`npm link` makes the command available as `quire`.

## Commands

| Command | What it does |
| --- | --- |
| `quire build [folder]` | writes the site |
| `quire check [folder]` | lists links that lead nowhere |
| `quire list [folder]` | shows the address and title of every note |
| `quire new <title> [folder]` | starts a note |
| `quire clean [folder]` | removes what quire wrote to the output folder |

`quire help build` explains one command and its options. The command comes
first, then its options and folder in any order.

Exit codes: 0 when all went well, 1 when `check` found broken links, 2 for
anything that stopped the command, such as a mistake in the settings. Broken
links are only warnings for `build`, which still exits with 0.

## How a site is laid out

`garden/Tomato plants.md` becomes `garden/tomato-plants/index.html`, so its
address is `/garden/tomato-plants/`. Every other file except `quire.json` is copied
to the same path in the site. Files and folders whose name starts with `.` or `_` are
skipped, and symbolic links are not followed.

quire keeps a list of the files it wrote in `.quire-manifest.json` in the
output folder. The next build uses it to skip files that are up to date and to
remove those that no longer belong to the site. Files that you put there
yourself are not removed.

## More

- [Writing notes](docs/writing-notes.md): fields, links and Markdown
- [Settings](docs/settings.md): `quire.json`
- [Publishing](docs/publishing.md): moving notes, redirects and hosts
- [Contributing](CONTRIBUTING.md)

## Tests

```
$ npm test
```

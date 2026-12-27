# Publishing

The output folder is a plain set of files that any web host can serve. Set
`base` if the site does not sit at the root of its host.

## Moving notes

The address of a note comes from its path, so it changes when you rename or
move the file. Give a note an `id` to have quire notice this. `quire new` adds
one for you.

```
---
id: tomato-plants
---
```

An id can be any text that no other note uses; using one twice is an error.
When a note with an id turns up at another address, the next build leaves a
redirect at the old one. This holds however often you move a note: each address
it had in an earlier build leads to where it is now.

quire keeps the addresses in `.quire/addresses.json` in the notes folder. Keep
that file with the notes, in version control for example. Without it, earlier
moves are forgotten. It is only written once a note has an id.

A page always goes before a redirect. If a new note takes an address that
another one left, the new note is shown there. Redirects to a note that is no
longer on the site are left out.

## Other addresses

Use `aliases` for addresses that quire can't know about, such as those of an
earlier site:

```
---
aliases: 2019/tomatoes, plants
---
```

They are turned into addresses in the same way as file names: `Old Plants`
gives `/old-plants/`. If two notes have the same alias, the first in the order
of their paths gets it.

## How redirects work

Each redirect is a small page that sends the reader on, which works on every
host. The same redirects are listed in `_redirects`, one on each line with the
status 301, for hosts that read such a file. The file is left out if there are
no redirects.

## Names that clash

Two files can lead to one address, such as `To do.md` and `to-do.md`. The first
in the order of their paths keeps it, and the next gets `-2` at the end. If a
file you add has the same path as one that quire makes, such as `style.css` at
the top of the notes folder, the build stops with exit code 2.

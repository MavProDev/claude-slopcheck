# The settings file

The file is made of `key = value` lines, grouped in sections. Lines that start
with `#` or `;` are comments. A `#` further along a line is part of the value.

## Above the first section

| Key       | Meaning                                                          |
|-----------|------------------------------------------------------------------|
| `state`   | the state file; default `logtidy.state.json` beside the settings |
| `include` | a pattern for more settings files; may be repeated               |

Included files hold sections only: `state` and `include` belong in the main file.
A pattern that matches nothing is fine.

## Groups

Every other section is a group of logs. Its name is used in messages and must
be unique across all files.

| Key              | Default  | Meaning                                              |
|------------------|----------|------------------------------------------------------|
| `path`           | required | a log or a pattern such as `*.log`; may be repeated  |
| `max_size`       | 0        | rotate once the log is at least this large           |
| `every`          | 0        | rotate once the log's current file is this old       |
| `mode`           | `rename` | `rename` or `copy`, see below                        |
| `archive_dir`    |          | folder for the archives; if unset, beside the log    |
| `compress`       | `yes`    | gzip the archives                                    |
| `compress_delay` | 1        | leave this many of the newest archives uncompressed  |
| `keep`           | 0        | keep at most this many archives per log              |
| `keep_for`       | 0        | remove archives older than this                      |
| `keep_total`     | 0        | remove the oldest archives above this total per log  |

A 0 switches a limit off. A group needs `max_size` or `every`, and with both,
whichever is reached first counts. Empty logs are never rotated.

`[defaults]` takes the same keys except `path`. It applies to every group,
including those in included files, wherever it stands. There can be only one. A
key set in the group itself wins, also when it is set to 0 or `no`.

## Paths

A relative path is taken from the folder of the file it is written in, not from
the current directory. That goes for `path`, `archive_dir`, `state` and
`include`.

Patterns know `*`, `?` and `[a-z]`; `*` does not cross a `/`. Symbolic links and
logtidy's own archives are skipped, so `app.log*` is a safe pattern.

A missing `archive_dir` is created on the first rotation. With `mode = rename`
it must be on the same filesystem as the log.

Two logs with the same file name cannot share an `archive_dir`, and a log cannot
be in two groups. The first one is handled and the other is reported as failed.

## Values

Sizes are bytes, or a number with `K`, `M`, `G` or `T`, in steps of 1024.
Fractions such as `1.5G` are fine.

Ages are whole numbers of up to four digits with `s`, `m` (minutes), `h`, `d` or
`w`, such as `36h`.

Switches are `yes` or `no`.

## Age of a log

`every` counts from the last rotation, whatever caused it. For a log that
logtidy hasn't met before, it counts from the first run that sees it.

## Modes

`rename` moves the log away and puts an empty file with the same permissions in
its place. A program that keeps the log open goes on writing to the archive until
it opens the log again. Leave `compress_delay` at 1 or more for such programs.

`copy` copies the log and then empties it. The program can keep it open, but must
open it for appending. Lines written between the two steps are lost.

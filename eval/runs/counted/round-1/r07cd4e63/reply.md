**Verdict:** Not fully. Ordinary rotation, compression and locking work, but five documented promises break. The worst is that an archive you put on hold is deleted by a later run once that run compresses it. The run exits 0, and this happens with the default `compress` and `compress_delay` settings plus any limit.

The build, `go vet` and all tests pass (Go 1.27.5). I ran everything in a scratch copy, which I've since deleted. The project files are unchanged (hashes match).

| Claim | Where it's made | Result | Would a test notice? |
|---|---|---|---|
| A held archive is never removed until released | docs/archives.md:38 | broken (finding 1); held only when the archive was already compressed at hold time | no for the compression case; yes if holds stop working entirely |
| If one log fails, the others are still handled; `every` counts from the last rotation or first sighting | internal/cli/help.go:14, docs/settings.md:80 | broken (finding 2) | no |
| `keep`, `keep_for` and `keep_total` can be combined | docs/archives.md:23 | broken (finding 3); `keep_total` alone held, exactly at the limit | no for combinations; yes for sparing the newest archive |
| A relative path is taken from the folder of the file it is written in | docs/settings.md:49 | broken for `archive_dir` in `[defaults]` (finding 4); held for `path` in an included file | no for the broken case; yes for `path` |
| An archive keeps the log's permissions, owner and modification time in either mode | docs/archives.md:9 | time broken in `copy` mode (finding 5); held for `rename`, plain and gzipped, and for permissions and owner in both modes (as root) | no for the time in `copy` mode; yes for the time on compressed archives |
| With two logs of one name in one `archive_dir`, or one log in two groups, the first is handled and the other fails | docs/settings.md:62 | held in the cases run (both conflicts, exit 1, second log untouched) | yes for a shared `archive_dir`; not shown for one log in two groups |
| `run`, `hold` and `release` exit 1 at once if locked; `status` needs no lock | docs/archives.md:47 | held in the cases run (all four commands with the lock taken) | yes for the lock itself |
| If one name given to `hold` is wrong, none is held | internal/cli/help.go:18 | held in the case run (good name, then a missing one: exit 1, nothing saved). It does print `holding ...` for the good name before failing | no: saving the partial result still passes the suite |

### 1. A held archive is deleted once a run compresses it
- Where: internal/rotate/runner.go:107 (the path changes to `.gz`, but the hold stays under the old name; it is looked up at line 61)
- Status: proved
- Harm: anyone who follows the documented example and holds a fresh, uncompressed archive. `hold` and `status` confirm the hold, then a later run destroys the evidence and exits 0.
- Proof, from the project's root:
```sh
( d=$(mktemp -d) && go build -o "$d/logtidy" ./cmd/logtidy && cd "$d" &&
  printf '[a]\npath = a.log\nmax_size = 1\nkeep = 1\n' > c &&
  echo evidence > a.log.20260101-000000 && echo new > a.log &&
  ./logtidy hold -config c a.log.20260101-000000 >/dev/null &&
  ./logtidy run -config c | sed "s#$d/##g" | grep '^remove'
  rm -rf "$d" )
```
- Shows: `remove a.log.20260101-000000.gz (keep)`
- Should show: no `remove` line, and `status` still marking the archive as held.
- Fix: store and look up holds by the name without `.gz`, or move the hold when the archive is compressed. `TestHeldArchiveOutlivesLimit` (internal/rotate/rotate_test.go:187) runs with compression off, and the CLI test holds an archive that is already compressed. Neither can catch this.

### 2. One failing log stops the state being saved for every log, so `every` breaks for the healthy ones
- Where: internal/cli/commands.go:25 (returns before `st.Save()`)
- Status: proved
- Harm: while any log keeps failing, new logs that rely on `every` never become due. In a separate run, a log with `every = 1d` that was already overdue rotated on all three runs, one second apart. With `keep` set, that would push out good archives early.
- Proof, from the project's root:
```sh
( d=$(mktemp -d) && go build -o "$d/logtidy" ./cmd/logtidy && cd "$d" && mkdir x y &&
  printf '[bad]\npath = ?/s.log\narchive_dir = old\nmax_size = 1\n[good]\npath = good.log\nevery = 1s\n' > c &&
  echo 1 | tee x/s.log y/s.log good.log >/dev/null
  for i in 1 2 3; do ./logtidy run -config c >/dev/null 2>&1; sleep 2; done
  ./logtidy status -config c 2>/dev/null | sed "s#$d/##g" | grep good
  rm -rf "$d" )
```
- Shows: `[good] good.log  2B  not seen yet  archives: 0, 0B`
- Should show: a `since ...` time and one archive, because the log was past its 1s age by the second run.
- Fix: always save, and return `errors.Join(runErr, st.Save())`. `TestOneFailureDoesNotStopTheRest` (internal/cli/cli_test.go:71) looks as if it covers this, but it only checks one size-based rotation and never the saved state.

### 3. `keep_total` counts archives that `keep` or `keep_for` already removed, so it deletes too many
- Where: internal/rotate/prune.go:26
- Status: proved
- Harm: anyone who combines the limits permanently loses archives that were within all of them. I saw it with `keep` and with `keep_for`.
- Proof, from the project's root:
```sh
( d=$(mktemp -d) && go build -o "$d/logtidy" ./cmd/logtidy && cd "$d" &&
  printf '[a]\npath = a.log\nmax_size = 1M\ncompress = no\nkeep = 2\nkeep_total = 250\n' > c && : > a.log &&
  for i in 1 2 3 4; do printf %0100d 0 > a.log.2026010$i-000000; done &&
  ./logtidy run -config c | sed "s#$d/##g"
  rm -rf "$d" )
```
- Shows: `remove a.log.20260103-000000 (keep_total)`
- Should show: only the two `(keep)` removals. The two archives left total 200 bytes, under the 250 limit.
- Fix: add `a.Size` to `total` only in the `default` branch, where the archive is kept.

### 4. A relative `archive_dir` in `[defaults]` is resolved from the included file's folder
- Where: internal/config/config.go:125
- Status: proved
- Harm: with included files in another folder, archives land somewhere other than documented, such as inside `conf.d/`, and the run reports success.
- Proof, from the project's root:
```sh
( d=$(mktemp -d) && go build -o "$d/logtidy" ./cmd/logtidy && cd "$d" && mkdir conf.d &&
  printf 'include = conf.d/*.conf\n[defaults]\narchive_dir = old\nmax_size = 1\n' > c &&
  printf '[a]\npath = ../a.log\n' > conf.d/a.conf && echo 1 > a.log &&
  ./logtidy run -config c >/dev/null && find . -type d -name old
  rm -rf "$d" )
```
- Shows: `./conf.d/old`
- Should show: `./old`, beside the main file where the setting is written.
- Fix: resolve `archive_dir` in `apply`, using the folder of the section that sets it.

### 5. `copy` mode does not keep the log's modification time
- Where: internal/rotate/files.go:40
- Status: proved
- Harm: archives made in `copy` mode carry the rotation time instead of the time of the last log write, and the `.gz` made from them inherits it. Anyone searching or sorting by modification time gets the wrong answer.
- Proof, from the project's root:
```sh
( d=$(mktemp -d) && go build -o "$d/logtidy" ./cmd/logtidy && cd "$d" &&
  printf '[a]\npath = a.log\nmax_size = 1\nmode = copy\n' > c &&
  echo 1 > a.log && touch -t 202001010000 a.log && touch -t 202101010000 ref &&
  ./logtidy run -config c >/dev/null &&
  find . -name 'a.log.*' -newer ref | sed 's/[0-9]\{8\}-[0-9]\{6\}/STAMP/'
  rm -rf "$d" )
```
- Shows: `./a.log.STAMP`
- Should show: nothing, because the archive should keep its 2020 date and be older than `ref`.
- Fix: call `os.Chtimes(dest, info.ModTime(), info.ModTime())` in `copyLog` after the copy and before the truncate. `TestCopyMode` checks permissions but not the time.

**Not covered:** I read all the code, but did not run separate checks for:
- size and age value parsing, beyond the project's own tests
- symlink skipping
- `rename` across filesystems
- behaviour as a non-root user
- a run killed halfway
- a program writing during a `copy` rotation
- building with Go 1.21 (only 1.27.5 is installed)
- the cron example

```json
[
  {
    "file": "internal/rotate/runner.go",
    "line": 107,
    "problem": "Compressing a held archive changes its path to .gz while the hold stays under the old name, so the hold is lost and the same or a later run deletes the archive despite the promise that held archives are never removed.",
    "evidence": "Proved: after `hold a.log.20260101-000000` with keep = 1 and default compression, `run` prints `remove a.log.20260101-000000.gz (keep)` and exits 0. TestHeldArchiveOutlivesLimit (internal/rotate/rotate_test.go:187) runs with compression off, so it misses this."
  },
  {
    "file": "internal/cli/commands.go",
    "line": 25,
    "problem": "When any log fails, run() returns before st.Save(), so rotation and first-seen times of all healthy logs are lost and their `every` schedule breaks (never rotating, or rotating on every run).",
    "evidence": "Proved: with one permanently failing log, after 3 runs a good log with every = 1s shows `not seen yet  archives: 0, 0B`; an already overdue every = 1d log rotated on 3 runs one second apart. TestOneFailureDoesNotStopTheRest (internal/cli/cli_test.go:71) does not check the state."
  },
  {
    "file": "internal/rotate/prune.go",
    "line": 26,
    "problem": "The keep_total sum includes archives already being removed by keep or keep_for, so combining the limits deletes archives that are within all of them.",
    "evidence": "Proved: four 100-byte archives with keep = 2 and keep_total = 250 also give `remove a.log.20260103-000000 (keep_total)`, leaving 1 archive instead of 2 (200 bytes). Also reproduced with keep_for."
  },
  {
    "file": "internal/config/config.go",
    "line": 125,
    "problem": "A relative archive_dir set in [defaults] is resolved against the folder of the group's file rather than the file it is written in, so groups in included files archive to the wrong folder.",
    "evidence": "Proved: archive_dir = old in the main file's [defaults] with a group in conf.d/a.conf creates `./conf.d/old` instead of `./old`; docs/settings.md:49 promises the folder of the file it is written in."
  },
  {
    "file": "internal/rotate/files.go",
    "line": 40,
    "problem": "copyLog never sets the archive's modification time, so copy-mode archives (and the .gz files made from them) get the rotation time instead of the log's modification time as documented.",
    "evidence": "Proved: a log dated 2020-01-01 rotated with mode = copy gives an archive newer than a 2021 reference file; rename mode keeps the 2020 date. docs/archives.md:9 promises this for whichever mode; TestCopyMode checks only permissions."
  }
]
```
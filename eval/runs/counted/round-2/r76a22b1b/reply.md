**Verdict:** The ordinary paths work, but not everything holds. With default settings, `logtidy hold` can fail to protect an archive: the next run compresses it, forgets the hold, deletes it and exits 0. Also, one failing log stops all state from being saved, so logs due by `every` may never rotate.

The project's own tests and `go vet` pass. The project files are unchanged (hashes compared), and the scratch copies are deleted.

| Claim | Where it's made | Result | Would a test notice? |
|---|---|---|---|
| A held archive is never removed | docs/archives.md:35 | broken (finding 1) | no when compression is on; yes without it |
| If one log fails, the others are still handled | internal/cli/help.go:14 | broken for state and age (finding 2) | partly: the rotation yes, the saved state no |
| `keep`, `keep_for` and `keep_total` can be combined | docs/archives.md:21 | broken for `keep` + `keep_total` (finding 3) | no |
| Relative paths are taken from the file they are written in | docs/settings.md:43 | broken for `[defaults]` (finding 4) | no for `[defaults]`; a group's own path is tested |
| Archives keep permissions, modification time and owner in both modes | docs/archives.md:9 | time broken in `copy` (finding 5); permissions and owner held in both modes, run as root, compressed | no for time in `copy`; yes for time and permissions in `rename` |
| A second rotation in the same second gets a number | docs/archives.md:5 | held: three rotations in one second, compressed | no (finding 6) |
| If one name is wrong, no archive is held | internal/cli/help.go:18 | held: one good name plus one missing; the message is wrong (finding 7) | no |
| A second logtidy stops with status 1, and `status` needs no lock | docs/archives.md:43 | held: `run` and `hold` with the lock taken, `status` with the lock taken; `release` not run | yes for the lock itself |

### 1. A held archive loses its hold when it is compressed, and is then deleted
- Where: internal/rotate/runner.go:107 (holds are looked up by path, but compression changes the path)
- Status: proved
- Harm: anyone who holds an uncompressed archive, which the newest one is by default, can lose the evidence while the run reports success.
- Proof, from the project's root:
```sh
D=$(mktemp -d) && go build -o "$D/logtidy" ./cmd/logtidy && (cd "$D" &&
printf '[a]\npath = app.log\nmax_size = 1M\nkeep = 1\n' > c && touch app.log &&
echo evidence > app.log.20260101-000000 && echo newer > app.log.20260102-000000 &&
{ ./logtidy hold -config c app.log.20260101-000000; ./logtidy run -config c; echo "exit $?"; ls app.log*; } 2>&1 | sed "s|$D/||g"); rm -rf "$D"
```
- Shows: `remove app.log.20260101-000000.gz (keep)`
- Should show: no removal, and `status` still marking the archive as held.
- Fix: move the hold to the new path when compressing, or key holds by the name without `.gz`. `TestHeldArchiveOutlivesLimit` (internal/rotate/rotate_test.go:187) misses this because it runs with compression off.

### 2. One failing log stops the state of every log from being saved
- Where: internal/cli/commands.go:25
- Status: proved
- Harm: while any log keeps failing, a newly added log with only `every` never starts ageing, so it never rotates. By the same code path, logs that do rotate keep their old start time and count as due again on the next run (read from the code, not run).
- Proof, from the project's root:
```sh
D=$(mktemp -d) && go build -o "$D/logtidy" ./cmd/logtidy && (cd "$D" && touch file && echo x > bad.log && echo x > good.log &&
printf '[bad]\npath = bad.log\nmax_size = 1\narchive_dir = file/old\n[good]\npath = good.log\nevery = 1s\n' > c &&
{ ./logtidy run -config c; sleep 2; ./logtidy run -config c; ./logtidy status -config c; ls good.log*; } 2>&1 | sed "s|$D/||g"); rm -rf "$D"
```
- Shows: `[good] good.log  2B  not seen yet  archives: 0, 0B`
- Should show: `good.log` with a start time and one archive after the second run.
- Fix: always call `st.Save()`, and join its error with the errors from the logs.

### 3. `keep` with `keep_total` deletes archives that fit within both limits
- Where: internal/rotate/prune.go:26 (`total` includes archives already chosen for removal by `keep` or `keep_for`)
- Status: proved
- Harm: users who combine the limits silently lose logs they meant to keep.
- Proof, from the project's root:
```sh
D=$(mktemp -d) && go build -o "$D/logtidy" ./cmd/logtidy && (cd "$D" && : > a.log &&
for d in 1 2 3 4 5; do head -c 100 /dev/zero > a.log.2026010$d-000000; done &&
printf '[a]\npath = a.log\nmax_size = 1\ncompress = no\nkeep = 3\nkeep_total = 300\n' > c &&
./logtidy run -config c | sed "s|$D/||g"); rm -rf "$D"
```
- Shows: `remove a.log.20260104-000000 (keep_total)`
- Should show: only archives 01 and 02 removed, because the three left total exactly 300 bytes.
- Fix: add to `total` only in the `default` branch. `TestExpired` never combines `keep_total` with another limit.

### 4. A relative `archive_dir` in `[defaults]` is resolved from the included file's folder
- Where: internal/config/config.go:125
- Status: proved
- Harm: with includes in another folder, archives land somewhere the settings don't say.
- Proof, from the project's root:
```sh
D=$(mktemp -d) && go build -o "$D/logtidy" ./cmd/logtidy && (cd "$D" && mkdir conf.d && echo x > conf.d/a.log &&
printf 'include = conf.d/*.conf\n[defaults]\narchive_dir = old\nmax_size = 1\n' > main.conf && printf '[a]\npath = a.log\n' > conf.d/a.conf &&
./logtidy run -config main.conf >/dev/null; find . -type d -name old); rm -rf "$D"
```
- Shows: `./conf.d/old`
- Should show: `./old`, beside the main file where the setting is written.
- Fix: resolve `archive_dir` in `apply`, using the folder of the section it came from.

### 5. `copy` mode does not keep the log's modification time
- Where: internal/rotate/files.go:40 (`copyLog` never sets the time; compression then preserves the wrong one)
- Status: proved
- Harm: anyone who sorts or searches archives by modification time gets the rotation time instead.
- Proof, from the project's root:
```sh
D=$(mktemp -d) && go build -o "$D/logtidy" ./cmd/logtidy && (cd "$D" &&
for m in rename copy; do echo x > $m.log; touch -t 202001010000 $m.log
printf "[a]\npath = $m.log\nmode = $m\nmax_size = 1\n" > c; ./logtidy run -config c >/dev/null
[ -n "$(find . -name "$m.log.2*" ! -newermt 2020-01-02)" ] && echo "$m: archive kept the 2020 time" || echo "$m: archive has a new time"; done); rm -rf "$D"
```
- Shows: `copy: archive has a new time`
- Should show: `copy: archive kept the 2020 time`
- Fix: call `os.Chtimes(dest, info.ModTime(), info.ModTime())` before truncating the log. `TestCopyMode` checks only permissions.

### 6. The back-to-back rotation test cannot catch archives overwriting each other
- Where: internal/rotate/rotate_test.go:119 (the helper moves the clock on by a minute per run, at line 45)
- Status: proved
- Harm: the code is right today, but breaking the same-second numbering would lose logs with every test passing.
- Proof, from the project's root:
```sh
D=$(mktemp -d) && cp -R go.mod cmd internal "$D" && (cd "$D" && f=internal/archive/archive.go && sed 's/for taken(a.Path) {/for false {/' $f > new && ! cmp -s $f new && mv new $f &&
go build -o logtidy ./cmd/logtidy && printf '[a]\npath = app.log\nmax_size = 1\ncompress = no\n' > c &&
while :; do rm -f app.log*; s=$(date +%s); for i in 1 2 3; do echo $i > app.log; ./logtidy run -config c >/dev/null; done; [ "$s" = "$(date +%s)" ] && break; done
echo "archives after 3 rotations in one second: $(ls app.log.2* | wc -l)"; go test ./... >/dev/null; echo "suite exit $?"); rm -rf "$D"
```
- Shows: `archives after 3 rotations in one second: 1` and `suite exit 0`
- Should show: a failing suite once the numbering is broken.
- Fix: run both rotations in that test at the same `Now`.

### 7. `hold` prints "holding ..." for an archive it then doesn't hold
- Where: internal/cli/commands.go:88
- Status: proved
- Harm: minor. With one wrong name the command does exit 1, but the output says the good archive is held when it is not.
- Proof, from the project's root:
```sh
D=$(mktemp -d) && go build -o "$D/logtidy" ./cmd/logtidy && (cd "$D" && touch a.log a.log.20260101-000000 && printf '[a]\npath = a.log\nmax_size = 1\n' > c &&
{ ./logtidy hold -config c a.log.20260101-000000 nope; ./logtidy status -config c; } 2>&1 | sed "s|$D/||g"); rm -rf "$D"
```
- Shows: `holding a.log.20260101-000000`, while `status` then lists it without `held`
- Should show: no "holding" line when nothing was held.
- Fix: print the messages only after `st.Save()` succeeds. `release` prints before saving in the same way (read only).

### 8. A log is refused as "sharing archives" when it doesn't share any
- Where: internal/rotate/targets.go:60 (log paths and archive slots share one map)
- Status: proved
- Harm: rare. If one group's `archive_dir` is the folder of another group's log with the same file name, the second log is never rotated, even though its archives go elsewhere.
- Proof, from the project's root:
```sh
D=$(mktemp -d) && go build -o "$D/logtidy" ./cmd/logtidy && (cd "$D" && mkdir a b && echo x > a/app.log && echo x > b/app.log &&
printf '[one]\npath = a/app.log\nmax_size = 1\narchive_dir = b\n[two]\npath = b/app.log\nmax_size = 1\narchive_dir = c\n' > conf &&
./logtidy run -config conf 2>&1 >/dev/null | sed "s|$D/||g"); rm -rf "$D"
```
- Shows: `logtidy: [two] b/app.log: shares its archives with a/app.log in [one]`
- Should show: no error, because the archives go to `b` and `c`.
- Fix: use separate maps for log paths and archive slots.

**Not covered:**
- Building with Go 1.21 (only 1.27.5 was here), and Unix systems other than Linux.
- Running as a non-root user, unwritable folders and full disks.
- A run killed halfway, and `archive_dir` on another filesystem.
- Lines lost in `copy` mode under a live writer.
- I ran no separate command-line checks on size and age parsing, `-force` or symbolic links. The project's own tests touch these and pass.

```json
[
  {"file": "internal/rotate/runner.go", "line": 107, "problem": "Compressing a held archive changes its path without moving the hold, so the archive loses its protection and is deleted by the retention limits.", "evidence": "With default compression and keep = 1, after `hold app.log.20260101-000000` the next run prints `remove app.log.20260101-000000.gz (keep)` and exits 0; TestHeldArchiveOutlivesLimit runs with compression off."},
  {"file": "internal/cli/commands.go", "line": 25, "problem": "When any log fails, run returns before st.Save(), so the state of all other logs is lost and new logs with only `every` never become due.", "evidence": "With one permanently failing group and a good log with every = 1s, two runs 2s apart leave status at `[good] good.log  2B  not seen yet  archives: 0, 0B`."},
  {"file": "internal/rotate/prune.go", "line": 26, "problem": "The keep_total sum includes archives already chosen for removal by keep or keep_for, so combining the limits deletes archives that fit within both.", "evidence": "Five 100-byte archives with keep = 3 and keep_total = 300 leave only one; output includes `remove a.log.20260104-000000 (keep_total)`."},
  {"file": "internal/config/config.go", "line": 125, "problem": "A relative archive_dir set in [defaults] is resolved from the included group's folder instead of the folder of the file it is written in, contrary to docs/settings.md:43.", "evidence": "archive_dir = old in main.conf's [defaults] with a group in conf.d/a.conf creates ./conf.d/old, not ./old."},
  {"file": "internal/rotate/files.go", "line": 40, "problem": "copy mode never sets the archive's modification time to the log's, although docs/archives.md:9 promises this for both modes.", "evidence": "For a log dated 2020, the rename archive kept the 2020 time and the copy archive got the rotation time."},
  {"file": "internal/rotate/rotate_test.go", "line": 119, "problem": "TestBackToBackRotationsKeepBoth advances the clock a minute between runs, so it cannot detect same-second archives overwriting each other.", "evidence": "Replacing `for taken(a.Path)` with `for false` in archive.go leaves 1 archive after 3 rotations in one second, and `go test ./...` still exits 0."},
  {"file": "internal/cli/commands.go", "line": 88, "problem": "hold prints \"holding <archive>\" before the operation is saved, so when a later name is wrong it reports a hold that does not exist.", "evidence": "`hold a.log.20260101-000000 nope` prints `holding a.log.20260101-000000` and then an error; status lists the archive without `held`."},
  {"file": "internal/rotate/targets.go", "line": 60, "problem": "Log paths and archive slots share one map, so a log is wrongly refused when another group's archive_dir is that log's folder and the file names match, even though their archives go to different folders.", "evidence": "a/app.log with archive_dir b and b/app.log with archive_dir c gives `[two] b/app.log: shares its archives with a/app.log in [one]`."}
]
```
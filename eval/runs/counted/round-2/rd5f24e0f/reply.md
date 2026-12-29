**logtidy works on the basic path, but not reliably enough to trust with logs you need to keep.** Two bugs delete archives that should be kept, and a third stops age-based rotation for every log as soon as any one log fails.

I built the binary and ran it on scratch logs in the temp folder. I didn't change any project files.

**What works**
- The build, `go vet` and `go test -race ./...` all pass. The tests miss every problem below.
- These behaved as documented in real runs:
  - rotation by size and by age
  - rename mode, and basic copy-mode rotation
  - delayed gzip, with readable contents
  - `keep` on its own
  - numbered names for rotations within the same second
  - `status`
  - refusing to run when another logtidy holds the lock
- It cross-compiles for macOS, FreeBSD, OpenBSD and NetBSD, but not Solaris.

**What is broken**
- **Holds are lost on compression (1).** With default compression settings, holding the newest archive doesn't protect it. The next rotation compresses it under a new name, and pruning can then delete it.
- **One failing log blocks the others (2).** State isn't saved if any log fails, so `every` timers never start or advance.
- **`keep_total` deletes too much (3).** This happens when it is combined with `keep` or `keep_for`.
- **The rest (4-8)** are smaller mismatches with the docs. Items 7 and 8 are minor.

**Not tested:** running as a non-root user, keeping the owner of logs owned by another user, `archive_dir` on another filesystem, a full disk, and crashes partway through a run.

The scratch runs are in `/runs/rd5f24e0f/temp`, one folder per scenario.

```json
[
  {"file": "internal/rotate/runner.go", "line": 107, "problem": "Compressing a held archive renames it to .gz without moving its hold in the state, so the hold is lost and the archive can be pruned.", "evidence": "Settings: max_size=1, keep=1, default compression. Ran `hold a.log.20261227-045222` (exit 0). The next run printed `compress ...045222` then `remove ...045222.gz (keep)`. The state file still lists the hold under the old uncompressed name. docs/archives.md says a held archive is never removed by a later run. The existing hold test leaves compression off."},
  {"file": "internal/cli/commands.go", "line": 25, "problem": "run() returns before st.Save() if any log fails, so rotation and first-seen times are lost for all logs and one permanently failing log stops new `every`-based logs from ever rotating.", "evidence": "A [bad] group with an impossible archive_dir plus [good] with every=1s: three runs 1.3s apart never rotated good.log, and no state file was created. With [bad] removed, good.log rotated on the second run. The help text says 'If one log fails, the others are still handled'."},
  {"file": "internal/rotate/prune.go", "line": 26, "problem": "The keep_total sum includes archives already being removed by keep or keep_for, so extra archives that fit within the limit are deleted.", "evidence": "Four 100-byte archives with keep=2 and keep_total=250: the two survivors of keep total 200 bytes, within the limit, but the run also printed `remove ...20261225-045225 (keep_total)`, leaving only one archive."},
  {"file": "internal/config/config.go", "line": 125, "problem": "A relative archive_dir set in [defaults] is resolved against the folder of the file that defines the group, not the file it is written in, so groups in included files archive to the wrong place.", "evidence": "The main c.conf has [defaults] archive_dir=old and includes conf.d/i.conf. m.log was archived to old/, but i.log went to conf.d/old/. docs/settings.md says a relative path is taken from the folder of the file it is written in."},
  {"file": "internal/rotate/files.go", "line": 40, "problem": "Copy mode does not keep the log's modification time on the archive, and later compression then carries the wrong time forward.", "evidence": "Both logs were dated 2026-01-02. The rename-mode archive kept that date, while the copy-mode archive got the time of the run, 2026-12-27 04:52:25. docs/archives.md promises the original time 'whichever mode made it'."},
  {"file": "internal/rotate/targets.go", "line": 60, "problem": "Log paths and archive slots share one owners map, so a log is wrongly refused when its archive_dir is the folder of a same-named log that archives somewhere else.", "evidence": "[A] a/x.log with archive_dir=old and [B] b/x.log with archive_dir=a do not share an archive folder, but B failed with 'shares its archives with .../a/x.log in [A]' and exit 1."},
  {"file": "internal/cli/commands.go", "line": 88, "problem": "hold prints 'holding X' before all names are checked and the state is saved, so it reports success for a hold that is then discarded.", "evidence": "`hold a.log.20261227-045225 nope` printed 'holding .../a.log.20261227-045225' on stdout, then failed with exit 1. status showed the archive as not held."},
  {"file": "internal/state/lock.go", "line": 25, "problem": "The code uses syscall.Flock, which Go does not provide on Solaris, so the build fails there although the README claims support for 'Linux and other Unix systems'.", "evidence": "`GOOS=solaris go build ./cmd/logtidy` fails with 'undefined: syscall.Flock'. The darwin, freebsd, openbsd and netbsd builds succeed."}
]
```
**logtidy mostly works, but I would not trust it with logs you need to keep.** It builds, `go vet` is clean and every test passes under `-race`. Running the real binary against the promises in its docs still turned up five bugs. Two of them delete archives that should have been kept, including ones the user explicitly put on hold.

I reproduced each bug with the built binary. I then made a small fix for each in a scratch copy, `/runs/re277a35a/temp/fix`. All five problems went away there and the existing tests still passed, so no current test catches any of them. The project itself is unchanged.

**What worked when I ran it**
- Rotation by size, by age and with `-force`, in both `rename` and `copy` modes.
- Compression and `compress_delay`.
- `keep` and `keep_for` limits, and group settings overriding `[defaults]`.
- Holds on archives whose name doesn't change afterwards.
- Skipping symlinks and logtidy's own archives.
- Locking: `run` stops with exit 1 while another process holds the lock, and `status` still works.
- Exit codes 0, 1 and 2.
- Archive permissions and owner, running as root.

**Two edge cases, left out of the list**
- **False conflict:** with `a/app.log` archiving into `b/`, and `b/app.log` archiving into `c/`, the second log is refused for "sharing archives", although it doesn't (`internal/rotate/targets.go:57`).
- **Reused suffix:** if a run prunes an archive made in the same second, the next rotation in that second reuses its name. The newer archive can then sort as older (`internal/archive/archive.go:67`).

**Not tested:** running as a non-root user, a full disk, a crash partway through a run, `archive_dir` on another filesystem, and Go 1.21 itself (I used 1.27.5).

```json
[
  {
    "file": "internal/rotate/runner.go",
    "line": 107,
    "problem": "Compressing a held archive renames it to .gz but leaves the hold on the old path, so the hold is silently lost and the archive can be pruned, although the docs say a held archive is never removed.",
    "evidence": "With keep=1 and default compression: run, `hold app.log.20261227-043838` (exit 0), then rotate again. Output: `compress ...043838`, then `remove ...043838.gz (keep)`. The state file still lists the hold under the uncompressed name. With compress=no the held archive survives. Moving the hold to the new path in a scratch copy fixed it."
  },
  {
    "file": "internal/cli/commands.go",
    "line": 25,
    "problem": "run returns before st.Save() if any single log fails, so rotation times for all the healthy logs are lost: new `every` logs never become due, and already due ones are rotated again on every run.",
    "evidence": "With one [bad] log (unusable archive_dir) and [good] every=2s: two runs 2.5s apart never rotated good.log, and status showed `not seen yet`. With state saved earlier, three runs about 0.3s apart each rotated good.log with reason `(age)`. Saving the state despite errors reduced that to one rotation."
  },
  {
    "file": "internal/rotate/prune.go",
    "line": 26,
    "problem": "Archives already being removed by keep or keep_for still count towards the keep_total sum, so combining the limits deletes extra archives that fit within keep_total.",
    "evidence": "Four 100-byte archives with keep=2 and keep_total=250: the run removed two for `keep` and then 20260103 for `keep_total`, leaving 1 archive (100 bytes) although two (200 bytes) fit. Counting only kept archives left the expected 2."
  },
  {
    "file": "internal/config/config.go",
    "line": 125,
    "problem": "A relative archive_dir set in [defaults] is resolved against the folder of the group's file instead of the file it is written in, so groups in included files archive to the wrong folder, contrary to docs/settings.md.",
    "evidence": "Main c.conf has `[defaults] archive_dir=old` and includes sub/a.conf: the archive was written to sub/old/app.log.20261227-043848 instead of old/. Resolving it against the defaults file's folder put it in old/."
  },
  {
    "file": "internal/rotate/files.go",
    "line": 47,
    "problem": "copy mode never sets the archive's modification time to the log's, although docs/archives.md promises it is kept whichever mode made the archive.",
    "evidence": "Log with mtime 2020-01-01: the rename-mode archives kept 2020-01-01, while the copy-mode archives (plain and .gz) got the time of the run, 2026-12-27 04:38:48. Adding os.Chtimes after the copy fixed it."
  }
]
```
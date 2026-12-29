jobq mostly works, but four documented behaviours are broken, and I reproduced each one with the built binary. A fifth, minor problem affects unusual arguments. The existing tests catch none of them: `go vet` is clean and `go test -race ./...` passes in all 6 test packages. I changed nothing in the project. The binary and test queues are in /runs/rb357e601/temp.

**What I ran and saw work**
- **Several workers:** six `work --drain` processes on 60 jobs ran every job exactly once.
- **SIGTERM:** the worker finished its current job, recorded it, exited 0 and left the next job waiting.
- **Timeout:** the command and its background child were both killed.
- **Cancel, retry and job directory:** cancel, retry after cancel or death, and running in the directory where the job was added all behaved as documented.
- **Dependencies:** a dependent job stayed blocked while its dependency was dead, and ran once that was retried successfully.
- **File and exit codes:** `jobs.json` is readable by its owner only. The error exits I triggered returned the documented 1 and 3; the test suite covers 2.

**What I did not test**
- Power loss, macOS, and real waits of an hour or more.
- A naturally expired lease. For the crash finding I killed the worker with `kill -9`, then set `lease_until` in the past by hand instead of waiting.

**Why the tests miss these**
- The output test checks only the length of repeated `y` lines, not which end is kept.
- The lease test never checks the attempt count.
- No test checks the order of `list`.
- No test purges a job that another job depends on.

```json
[
  {
    "file": "internal/queue/purge.go",
    "line": 31,
    "problem": "Purge deletes a done job that a waiting job still depends on, and because status() treats a missing dependency as not done, the dependent job is blocked forever.",
    "evidence": "Added job 1 `true` and job 2 `--delay 1s --after 1 echo child`; ran `work --drain` (job 1 done), then `purge --older-than 0s` (purged 1). After the delay, `work --drain` ran nothing and `list` showed job 2 as `blocked`. The cause is `dep == nil || dep.State != Done` at internal/queue/job.go:73. The default 7d purge follows the same path."
  },
  {
    "file": "internal/queue/lease.go",
    "line": 50,
    "problem": "When a killed worker's lease expires, releaseExpired puts the job back without undoing the attempt counted by Claim, so the interrupted run uses up an attempt although docs/operations.md says it is not held against the job.",
    "evidence": "Job with `--attempts 1`, worker killed with kill -9 mid-run, lease_until then set in the past by hand: the next worker printed `giving up after 2 attempts` and `show` reported `attempts: 2 of 1`. With more attempts allowed, a crash costs one real retry and lengthens the backoff."
  },
  {
    "file": "internal/worker/exec.go",
    "line": 57,
    "problem": "The capture keeps the first 4096 bytes of a command's output, not the last 4096 as docs/file-format.md says, so the final error message of a long-running job is lost.",
    "evidence": "Job `sh -c 'seq 1 3000; echo FINAL-ERROR >&2; exit 1'`: the output in `show 1` ends at `1039`, `1040`, `104`, and FINAL-ERROR is missing."
  },
  {
    "file": "internal/queue/queue.go",
    "line": 75,
    "problem": "List returns jobs in id order and nothing sorts them, although docs/cli.md and `jobq help list` promise highest priority first.",
    "evidence": "Added a (low), b (normal), c (high): `jobq list` printed ids 1, 2, 3 with priorities -10, 0, 10; the documented order is 3, 2, 1."
  },
  {
    "file": "internal/store/store.go",
    "line": 52,
    "problem": "Minor: command arguments that are not valid UTF-8 (legal in Linux file names) are silently changed to U+FFFD when saved as JSON, so the job runs with a different argument instead of `add` refusing it.",
    "evidence": "`jobq add -- printf '%s' $'caf\\xe9'` was accepted, jobs.json stored the argument as `caf` plus the replacement character, and the job was reported as done."
  }
]
```
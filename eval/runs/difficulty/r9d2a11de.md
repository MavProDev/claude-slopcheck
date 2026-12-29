jobq mostly works, but four behaviours its docs promise are broken, and there are two edge-case bugs. All six reproduce with the built binary. The existing tests miss all six: `go build`, `go vet`, `gofmt` and `go test -race ./...` are clean.

**Broken**
1. A job waiting on another job is blocked forever if that other job is purged after finishing.
2. A run interrupted by a killed worker still uses up an attempt.
3. Saved output is the first 4096 bytes, not the last, so the end of a long log, where the error usually is, gets lost.
4. `list` prints in id order, not by priority.
5. Edge case: a program argument that isn't valid UTF-8 is silently changed.
6. Edge case: a near-maximum `--timeout` lets two workers run the same job.

**Confirmed working with the real binary**
- **Several workers:** 6 workers shared 60 jobs, and each job ran exactly once.
- **Stopping:** on SIGTERM the worker finished its current job, exited 0 and left the next job ready.
- **Killed worker:** after `kill -9`, the job was picked up again once its lease ran out.
- **Commands:** `--timeout`, `--after`, `--delay`, `cancel` and `retry` worked in the cases I ran, and `jobs.json` is readable by its owner only.

Claim order, backoff and exit codes are covered only by the project's own passing tests. I did not test macOS, real power loss, or a timeout killing child processes with the binary (a project test covers that last one).

A safety check blocked my first two test scripts, so neither ran. The first included `rm` cleanup. The second had no removals, but the check could not parse its inline `sh -c` scripts. I ran the main checks with plain programs as jobs and deleted nothing. The binary and test queues are still in `/runs/r9d2a11de/temp`. I changed no project files.

```json
[
  {
    "file": "internal/queue/purge.go",
    "line": 16,
    "problem": "Purge deletes done jobs that waiting jobs still depend on, and status() treats a missing dependency as not done, so the dependent job stays blocked forever.",
    "evidence": "`add true`; `add --after 1 --delay 3s echo hi`; `work --drain` (job 1 done); `purge --older-than 0s` printed `purged 1`; after 3.2s `work --drain` ran nothing and `list` showed job 2 `blocked`. The same steps without the purge gave `job 2: done`. The cause is `dep == nil || dep.State != Done` at internal/queue/job.go:73."
  },
  {
    "file": "internal/queue/lease.go",
    "line": 50,
    "problem": "releaseExpired puts an abandoned job back without undoing the Attempts++ from Claim, so an interrupted run counts against the job, although docs/operations.md says it keeps as many attempts as before.",
    "evidence": "Added a job with `--attempts 1`, ran `work --timeout 1s`, killed the worker with `kill -9`, and ran a new worker after the lease expired: it printed `giving up after 2 attempts` and `show` printed `attempts:  2 of 1`. With more attempts allowed, the job loses a retry and JOBQ_ATTEMPT and the backoff are too high."
  },
  {
    "file": "internal/worker/exec.go",
    "line": 57,
    "problem": "capture.Write keeps the first 4096 bytes of output and drops the rest, but docs/file-format.md promises the last 4096 bytes, so the final error messages of long output are lost.",
    "evidence": "`add seq 1 3000`, `work --drain`, `show 1 | tail -2` ended in `1040` and a cut-off `104` instead of `2999` and `3000`. TestExecuteLimitsOutput checks only the length, on repetitive `yes` output."
  },
  {
    "file": "internal/queue/queue.go",
    "line": 75,
    "problem": "List returns jobs in id order and nothing sorts them, although docs/cli.md and `help list` say the highest priority comes first.",
    "evidence": "Jobs added as low, normal, high were listed as 1 (-10), 2 (0), 3 (10) instead of 3, 2, 1."
  },
  {
    "file": "cmd/jobq/commands.go",
    "line": 67,
    "problem": "`add` accepts program arguments that are not valid UTF-8, such as some Linux file names, and JSON encoding silently replaces the bad bytes, so the job runs with a different argument than the one given.",
    "evidence": "`add printf %s $'a\\xff'` succeeded, but jobs.json contained bytes `a 357 277 275` (U+FFFD) instead of `a 377`."
  },
  {
    "file": "internal/worker/worker.go",
    "line": 31,
    "problem": "w.Timeout+leaseMargin overflows for a near-maximum --timeout that the CLI accepts, so the lease is already expired when it is created and a second worker runs the same job at the same time.",
    "evidence": "With `sleep 2` running under `work --drain --timeout 2562047h47m`, a second `work --drain` started 0.5s later also took job 1; jobs.json showed `\"run\": 2`. Only absurdly large timeouts trigger this."
  }
]
```
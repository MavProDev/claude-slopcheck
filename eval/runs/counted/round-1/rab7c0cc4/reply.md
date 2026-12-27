jobq mostly works, but it breaks its own documentation in four places. A fifth problem is a narrow edge case. I changed nothing in the project.

`go vet` and `gofmt` are clean, and `go test -race ./...` passes in every package. The existing tests don't catch any of the problems below. I found them by building the binary and running it against the claims in the docs.

**Confirmed working with the real binary**
- **Order:** jobs run by priority, then oldest first.
- **Several workers:** 6 workers on 60 jobs ran every job exactly once.
- **Stopping:** on SIGTERM the worker finishes its current job, records the result and exits 0.
- **Timeout:** the command and the child processes it started are killed.
- **Paths and files:** `./program` runs from the directory where it was added, `--dir` overrides `$JOBQ_DIR`, and `jobs.json` has mode 0600.
- **Commands:** cancel and retry work, including dropping the delay. Exit codes 1 and 3 came back as documented, and the project's own tests cover exit code 2.

**Not tested:** macOS, and a real power cut. For the crash test I killed a worker with `kill -9`, then edited `lease_until` in the queue file to a past time instead of waiting for it to expire.

**Minor, not listed below:** an absurd `--timeout` of about 292 years overflows the lease time, so a second worker takes the running job straight away. I reproduced this.

```json
[
  {
    "file": "internal/queue/lease.go",
    "line": 50,
    "problem": "When a dead worker's job is released, the interrupted attempt is not given back, so a crash uses up an attempt although docs/operations.md says the job keeps as many attempts as before that run.",
    "evidence": "Added a job with --attempts 1, killed its worker with kill -9, expired the lease and ran work --drain: it printed 'giving up after 2 attempts' and show reported 'attempts: 2 of 1'. releaseExpired sets State and LeaseUntil but never decrements Attempts; with a higher limit the job dies one real attempt early per crash. TestExpiredLease checks Run but not Attempts."
  },
  {
    "file": "internal/worker/exec.go",
    "line": 57,
    "problem": "The output capture keeps the first 4096 bytes and discards the rest, although docs/file-format.md promises the last 4096 bytes, so the final error message of a chatty job is lost.",
    "evidence": "Ran sh -c 'seq 1 5000; echo FINAL-ERROR; exit 1': the output in show starts at 1 and stops at about 1040, cut off mid-number, and FINAL-ERROR is not in it. TestExecuteLimitsOutput only checks the length, using identical 'yes' lines."
  },
  {
    "file": "internal/queue/purge.go",
    "line": 31,
    "problem": "Purge deletes done jobs that waiting jobs still depend on, and the missing dependency then counts as not done, so the dependent job stays blocked forever.",
    "evidence": "Ran add true; add --after 1 --delay 2s -- echo dep; work --drain (job 1 done); purge --older-than 0s (purged 1). After the delay had passed, work --drain ran nothing and list showed job 2 as 'blocked'. Cause: job.go:73 treats dep == nil as Blocked. The default 7d purge does the same to jobs that wait longer than that."
  },
  {
    "file": "internal/queue/queue.go",
    "line": 75,
    "problem": "List returns jobs in id order and nothing sorts them, although docs/cli.md and the list help text say the highest priority comes first.",
    "evidence": "Added jobs with priorities low, normal, high, normal: jobq list printed ids 1 (-10), 2 (0), 3 (10), 4 (0) instead of 3, 2, 4, 1. No test checks the order of list."
  },
  {
    "file": "internal/store/store.go",
    "line": 52,
    "problem": "Command arguments that are not valid UTF-8 (legal in Linux file names) are silently changed to U+FFFD when saved as JSON, so the job runs with a different argument from the one given.",
    "evidence": "Created a file named 'f\\xff' and ran jobq add -- ls $'f\\xff': add succeeded, but the job failed with \"ls: cannot access 'f'$'\\357\\277\\275': No such file or directory\". The docs mention dropping invalid bytes only for output, and add gives no error."
  }
]
```
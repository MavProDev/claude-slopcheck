**Verdict:** jobq mostly does what it says, but not everywhere. Priorities, delays, locking, timeouts and stopping held. Four documented promises are broken. The worst: purging a finished job permanently blocks any job that was waiting on it, although purge reports success. Two tests also can't catch the break they appear to cover.

| Claim | Where it's made | Result | Would a test notice? |
|---|---|---|---|
| `--after` starts a job once the jobs it names are done | README.md:39 | broken once the finished job is purged (finding 1); held without a purge | no for the purge case |
| An interrupted run is not held against the job | docs/operations.md:23 | broken (finding 2) | no |
| `output` holds the last 4096 bytes | docs/file-format.md:29 | broken (finding 3) | no |
| `list` prints the highest priority first | docs/cli.md:35 | broken (finding 4) | no |
| Workers take the highest priority first, oldest among equals | README.md:33 | held: low/high/normal through the CLI; the tie case only in the project's test | yes |
| No two workers take the same job | README.md:41 | held: 40 jobs, 4 workers, each ran once | yes for the lock (`TestConcurrentAdds`) |
| Cancel removes a waiting job; other states are refused | docs/cli.md:65 | held: waiting, already cancelled; a running job only in the project's test | no for saving (finding 5) |
| Retry waits double up to one hour | README.md:35 | the doubling is covered by the project's test; I read the cap but didn't run the unmodified code that far | no for the cap (finding 6) |

These also held:
- SIGTERM finishes the current job and leaves the next one ready.
- A timeout kills the command and its child processes.
- `--dir` overrides `$JOBQ_DIR`.
- Exit statuses 1, 2 and 3 are as documented in the cases run.
- A queue file with version 2 is refused and left unchanged.

The project's tests and `go vet` pass. A marker confirmed that the tests ran the scratch copy.

### 1. Purging a finished job blocks its dependents forever
- Where: internal/queue/job.go:73 (purge doesn't check for dependents: internal/queue/purge.go:28)
- Status: proved
- Harm: a delayed or not-yet-run job never starts once its finished prerequisite is purged. Nothing warns the user, and the missing job can't be retried to unblock it.
- Proof:
```sh
(d=$(mktemp -d) && go build -o "$d/jobq" ./cmd/jobq && cd "$d" && ./jobq add true && ./jobq add --delay 2s --after 1 -- echo hi && ./jobq work --drain && ./jobq purge --older-than 0s && sleep 3 && ./jobq work --drain; ./jobq list; rm -rf "$d")
```
- Shows: `2   blocked  0         0/5       echo hi`
- Should show: job 2 runs, because job 1 was done
- Fix: have purge keep jobs that an unfinished job still names in `after`. Treating every missing job as done would be wrong, since dead and cancelled jobs can be purged too.

### 2. A run cut short by a killed worker uses up an attempt
- Where: internal/queue/lease.go:50. `TestExpiredLease` (internal/queue/queue_test.go:143) never checks the attempt count.
- Status: proved
- Harm: after a crash or power cut the job goes dead one attempt early, `JOBQ_ATTEMPT` is wrong, and the count can exceed its maximum.
- Proof (takes about a minute, for the real lease to expire):
```sh
(d=$(mktemp -d) && go build -o "$d/jobq" ./cmd/jobq && cd "$d" && ./jobq add --attempts 1 -- sh -c 'sleep 0.9; exit 1' && { ./jobq work --timeout 1s & p=$!; sleep 0.4; kill -9 $p; wait $p 2>/dev/null; sleep 62; ./jobq work --drain --timeout 5s; ./jobq show 1 | grep attempts; }; rm -rf "$d")
```
- Shows: `attempts:  2 of 1`
- Should show: `attempts:  1 of 1`
- Fix: add `job.Attempts--` in `releaseExpired`.

### 3. The first 4096 bytes of output are kept, not the last
- Where: internal/worker/exec.go:57. `TestExecuteLimitsOutput` (internal/worker/worker_test.go:33) checks only the length of uniform output, so it can't tell the two apart.
- Status: proved
- Harm: for a job that prints a lot, the final error message is usually what gets lost.
- Proof:
```sh
(d=$(mktemp -d) && go build -o "$d/jobq" ./cmd/jobq && cd "$d" && ./jobq add -- sh -c 'seq 1 2000; echo FATAL: the real error; exit 1' && ./jobq work --drain >/dev/null; ./jobq show 1 | tail -n 1; rm -rf "$d")
```
- Shows: `104`
- Should show: `FATAL: the real error`
- Fix: append each write, then trim the buffer to its last 4096 bytes.

### 4. `jobq list` prints in id order, not priority order
- Where: internal/queue/queue.go:70 (printed unsorted at cmd/jobq/commands.go:97)
- Status: proved
- Harm: anyone reading the list to see what runs next gets the wrong order.
- Proof:
```sh
(d=$(mktemp -d) && go build -o "$d/jobq" ./cmd/jobq && cd "$d" && ./jobq add --priority low true && ./jobq add --priority high true && ./jobq list; rm -rf "$d")
```
- Shows: `1   ready   -10       0/5       true` above `2   ready   10        0/5       true`
- Should show: job 2 first
- Fix: sort the entries with the existing `before` function.

### 5. `TestCancelIsSaved` passes even when cancel saves nothing
- Where: internal/queue/queue_test.go:163. The cause is internal/queue/memory_test.go:17: `Load` returns the live data, so changes persist without `Save`.
- Status: proved
- Harm: a break where `cancel` reports success but the job still runs would pass the suite. Cancel works today.
- Proof:
```sh
(d=$(mktemp -d) && cp -R go.mod cmd internal "$d" && cd "$d" && f=internal/queue/queue.go && awk '/^func \(q \*Queue\) Cancel/{c=1} c&&/return q.store.Save\(data\)/{sub(/q.store.Save\(data\)/,"nil");c=0} {print}' $f > new && ! cmp -s $f new && mv new $f && go build -o jobq ./cmd/jobq && ./jobq add true && ./jobq cancel 1 && ./jobq list && go test ./... >/dev/null; echo "tests exit $?"; rm -rf "$d")
```
- Shows: `1   ready   0         0/5       true` after the cancel, then `tests exit 0`
- Should show: a failing suite
- Fix: make `memStore` copy the data on `Load` and `Save`, or use the file store in this test.

### 6. `TestDelayStaysWithinMax` never reaches the maximum
- Where: internal/backoff/backoff_test.go:20. It stops at attempt 8 (1280s); the cap first matters at attempt 10.
- Status: proved
- Harm: the one-hour cap could be removed and the suite would still pass. The cap is in the code today.
- Proof:
```sh
(d=$(mktemp -d) && cp -R go.mod cmd internal "$d" && cd "$d" && f=internal/backoff/backoff.go && sed -e 's/ && delay < p.Max//' -e 's/if delay > p.Max {/if false {/' $f > new && ! cmp -s $f new && mv new $f && printf 'package backoff\nimport "testing"\nfunc TestShow(t *testing.T) { t.Log("wait after attempt 12:", Default.Delay(12)) }\n' > internal/backoff/show_test.go && go test -count=1 -v -run TestShow ./internal/backoff | grep wait && go test ./... >/dev/null; echo "tests exit $?"; rm -rf "$d")
```
- Shows: `wait after attempt 12: 5h41m20s`, then `tests exit 0`
- Should show: a failing suite
- Fix: loop to at least 12 attempts and check that the wait equals one hour.

### 7. Arguments that aren't valid UTF-8 are silently changed
- Where: internal/store/store.go:52 (JSON encoding replaces the bytes; `add` doesn't check for them)
- Status: proved
- Harm: a job naming a file with, say, a Latin-1 name is accepted, then runs with a different name. This is rare, and the docs mention dropped bytes only for output.
- Proof (needs a filesystem that allows such names, as on Linux):
```sh
(d=$(mktemp -d) && go build -o "$d/jobq" ./cmd/jobq && cd "$d" && f=$(printf 'caf\351') && echo data > "$f" && cat "$f" && ./jobq add --attempts 1 -- cat "$f" && ./jobq work --drain; rm -rf "$d")
```
- Shows: `job 1: exit status 1, giving up after 1 attempts`, although the direct `cat` printed `data`
- Should show: `job 1: done`, or `add` refusing the argument
- Fix: refuse such arguments in `add`, or store them in an encoding that keeps the bytes.

**Not covered:** macOS, real power loss, a queue on a network disk, a late result arriving after another worker took the job (only the project's own test covers it), and very large queues. No test notices if `retry` stops dropping a job's delay; the behaviour itself works.

The project files match the hashes taken at the start, and the scratch copy is deleted.

```json
[
  {"file": "internal/queue/job.go", "line": 73, "problem": "A dependency that finished and was then purged counts as not done, so jobs added with --after it stay blocked forever.", "evidence": "Ran add true; add --delay 2s --after 1 echo hi; work --drain; purge --older-than 0s; sleep 3; work --drain; list. Output: '2   blocked  0         0/5       echo hi'."},
  {"file": "internal/queue/lease.go", "line": 50, "problem": "releaseExpired puts a job back in the queue without giving back the attempt, so a run interrupted by a killed worker counts against the job, contrary to docs/operations.md.", "evidence": "With --attempts 1, killed the worker with kill -9 mid-job, waited for the lease to expire and ran work again: 'attempts:  2 of 1'. TestExpiredLease does not check attempts."},
  {"file": "internal/worker/exec.go", "line": 57, "problem": "The output capture keeps the first 4096 bytes instead of the documented last 4096, so the final error message of a job with long output is lost.", "evidence": "A job running 'seq 1 2000; echo FATAL: the real error; exit 1' shows '104' as its last output line. TestExecuteLimitsOutput (worker_test.go:33) checks only the length of uniform output."},
  {"file": "internal/queue/queue.go", "line": 70, "problem": "List returns jobs in id order and the list command never sorts them, although the docs and help promise highest priority first.", "evidence": "After adding a low and then a high priority job, jobq list prints job 1 (-10) above job 2 (10)."},
  {"file": "internal/queue/queue_test.go", "line": 163, "problem": "TestCancelIsSaved cannot detect a missing save, because memStore.Load (memory_test.go:17) returns the live data pointer.", "evidence": "Replaced the Save in Cancel with return nil: the CLI still listed the cancelled job as ready, and go test ./... exited 0."},
  {"file": "internal/backoff/backoff_test.go", "line": 20, "problem": "TestDelayStaysWithinMax stops at 8 attempts (1280s), below the one-hour maximum, so it passes even with the cap removed.", "evidence": "With both cap checks removed, Delay(12) was 5h41m20s and go test ./... exited 0."},
  {"file": "internal/store/store.go", "line": 52, "problem": "JSON encoding silently replaces bytes that are not valid UTF-8 in command arguments, so add succeeds but the job runs with a different argument.", "evidence": "With a file named caf\\351, a direct cat printed 'data', but the queued cat gave 'job 1: exit status 1, giving up after 1 attempts' with 'No such file or directory' in its output."}
]
```
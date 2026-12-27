**Verdict:** jobq mostly does what it says, but four documented promises are false. The worst is crash recovery: a run cut short by a killed worker uses up an attempt, so a job can be declared dead without the tries it was promised. Two tests also give false comfort. The project's own suite, `go vet` and the race detector all pass.

| Claim | Where it's made | Result | Would a test notice? |
|---|---|---|---|
| An interrupted run is not held against the job | docs/operations.md:22 | broken (finding 1) | no |
| `--after` starts a job once the jobs it follows are done | README.md:31 | held for a normal, cancelled-then-retried and unknown dependency; broken once the done job is purged (finding 2) | yes, except for the purge case |
| The last 4096 bytes of output are kept | docs/file-format.md:31 | broken (finding 3) | no |
| `list` shows highest priority first | docs/cli.md:29 | broken (finding 4) | no |
| `cancel` takes a waiting job out; other states are refused | docs/cli.md:57 | held for waiting, already cancelled, missing id | no for the save (finding 5) |
| Retry waits are 10s, 20s, 40s and so on, up to an hour | README.md:28 | first waits held in the project's tests; cap not run on the unmodified code, only read | doubling yes, cap no (finding 6) |
| No two workers take the same job | README.md:33 | held: 60 jobs, 6 workers, each ran once | yes |
| Timeout kills the command and its children; SIGTERM lets the current job finish | docs/operations.md:6, :12 | held: background child killed; job finished, next one left alone, exit 0 | yes |

### 1. A run interrupted by a worker crash uses up one of the job's attempts
- Where: internal/queue/lease.go:49 (`releaseExpired` never gives back the attempt added at line 35)
- Status: proved
- Harm: after a crash or power cut, a job goes dead one try early. With `--attempts 1`, the first real failure is reported as the second attempt.
- Proof, from the project's root:
```sh
D=$(mktemp -d) && go build -o "$D/jobq" ./cmd/jobq && (cd "$D" && export JOBQ_DIR="$D/q" &&
./jobq add --attempts 2 -- sh -c 'sleep 2; exit 1' >/dev/null
./jobq work & p=$!; sleep 1; kill -9 $p; wait $p 2>/dev/null
# move the lease into the past instead of waiting 11 minutes
sed 's/"lease_until": "[0-9]*/"lease_until": "2001/' q/jobs.json > new && cp new q/jobs.json
./jobq work --drain); rm -rf "${D:?}"
```
- Shows: `job 1: exit status 1, giving up after 2 attempts`
- Should show: `attempt 1 of 2, next at ...`, because only one run counted
- Fix: add `job.Attempts--` in `releaseExpired`, and assert `Attempts` in `TestExpiredLease`, which currently checks only `Run`.

### 2. Purging a finished job permanently blocks the jobs that come after it
- Where: internal/queue/job.go:73 (a missing dependency counts as not done); internal/queue/purge.go:16 (purge ignores dependents)
- Status: proved
- Harm: `purge` reports success, but a dependent that is still waiting never runs and gives no error. With the default `7d`, this hits dependents delayed or retrying for longer than a week. `retry` refuses the stuck job because it is "waiting".
- Proof, from the project's root:
```sh
D=$(mktemp -d) && go build -o "$D/jobq" ./cmd/jobq && (cd "$D" && export JOBQ_DIR="$D/q" &&
./jobq add true && ./jobq add --delay 1s --after 1 -- echo hi && ./jobq work --drain &&
./jobq purge --older-than 0s && sleep 2 && ./jobq work --drain && ./jobq list); rm -rf "${D:?}"
```
- Shows: `2   blocked  0         0/5       echo hi`
- Should show: `job 2: done`, because job 1 was done
- Fix: have purge keep any job that a waiting job still lists in `after`. Treating every missing id as done would be wrong, because cancelled and dead jobs can be purged too.

### 3. The saved output is the first 4096 bytes, not the last
- Where: internal/worker/exec.go:57; the test that misses it is internal/worker/worker_test.go:33
- Status: proved
- Harm: for any job with long output, `show` drops the end, which is usually where the error is.
- Proof, from the project's root:
```sh
D=$(mktemp -d) && go build -o "$D/jobq" ./cmd/jobq && (cd "$D" && export JOBQ_DIR="$D/q" &&
./jobq add -- sh -c 'seq 1 2000; echo FINAL-ERROR' && ./jobq work --drain && ./jobq show 1 | tail -n 2); rm -rf "${D:?}"
```
- Shows: `1040`, followed by a cut-off `104`
- Should show: `2000`, then `FINAL-ERROR`
- Fix: append each write, then keep only the last 4096 bytes. `TestExecuteLimitsOutput` prints identical lines and checks only the length, so it passes with either end kept (I tried both). Make it check for a distinct last line.

### 4. `jobq list` prints jobs in id order, not by priority
- Where: internal/queue/queue.go:76 (nothing sorts the entries)
- Status: proved
- Harm: anyone reading the list to see what runs next is misled. Workers themselves do pick by priority.
- Proof, from the project's root:
```sh
D=$(mktemp -d) && go build -o "$D/jobq" ./cmd/jobq && (cd "$D" && export JOBQ_DIR="$D/q" &&
./jobq add --priority low true && ./jobq add --priority high true && ./jobq list); rm -rf "${D:?}"
```
- Shows: `1   ready   -10       0/5       true` above `2   ready   10        0/5       true`
- Should show: job 2 first
- Fix: sort the entries with the existing `before` function.

### 5. `TestCancelIsSaved` passes even when cancel saves nothing
- Where: internal/queue/queue_test.go:163; cause at internal/queue/memory_test.go:16 (`Load` returns the live pointer, so changes stick without `Save`)
- Status: proved
- Harm: cancel works today. If its save were lost, `cancel` would report success, the job would still run, and the suite would stay green.
- Proof, from the project's root:
```sh
D=$(mktemp -d) && cp -R go.mod cmd internal "$D" && (cd "$D" && export JOBQ_DIR="$D/q" && f=internal/queue/queue.go &&
awk '/job.State = Cancelled/{c=1} c&&/return q.store.Save/{sub(/q.store.Save\(data\)/,"nil");c=0} {print}' $f > new &&
! cmp -s $f new && cp new $f && go build -o jobq ./cmd/jobq &&
./jobq add echo hi && ./jobq cancel 1 && ./jobq work --drain && go test -count=1 ./... >/dev/null; echo "suite exit $?"); rm -rf "${D:?}"
```
- Shows: `job 1: done` (the cancelled job ran), then `suite exit 0`
- Should show: a non-zero suite exit
- Fix: make `memStore.Load` return a deep copy.

### 6. `TestDelayStaysWithinMax` never reaches the one-hour cap
- Where: internal/backoff/backoff_test.go:20 (stops at attempt 8, which is 1280s; the cap first matters at attempt 10)
- Status: proved
- Harm: the cap could break unnoticed, giving longer waits to jobs added with `--attempts` above 10.
- Proof, from the project's root:
```sh
D=$(mktemp -d) && cp -R go.mod cmd internal "$D" && (cd "$D" && f=internal/backoff/backoff.go &&
sed 's/if delay > p.Max {/if false {/' $f > new && ! cmp -s $f new && cp new $f && mkdir cmd/x &&
printf 'package main\nimport "example.org/jobq/internal/backoff"\nfunc main() { println(backoff.Default.Delay(10).String()) }\n' > cmd/x/main.go &&
go run ./cmd/x 2>&1 && go test -count=1 ./... >/dev/null; echo "suite exit $?"); rm -rf "${D:?}"
```
- Shows: `1h25m20s`, then `suite exit 0`
- Should show: a non-zero suite exit
- Fix: loop to at least 10 attempts, and assert that attempt 10 is exactly one hour.

**Not covered:** 
- **Crash during a save:** a crash or power cut in the middle of writing `jobs.json` was not simulated. Replacing the atomic rename with a plain write also left the suite green, so no test protects that promise.
- **Platforms and versions:** macOS and Go 1.24 were not tried; this ran on Linux with Go 1.27.5.
- **Real lease expiry:** I moved the lease time back in the file rather than waiting it out.
- **Late results:** dropping a late result was checked only through the project's own test.

The project files are unchanged (hashes match) and the scratch copy is deleted.

```json
[
  {"file": "internal/queue/lease.go", "line": 49, "problem": "When a worker is killed mid-job, releaseExpired returns the job to waiting without giving back the attempt, so the interrupted run counts against the job although docs/operations.md promises it does not.", "evidence": "With --attempts 2, after kill -9 of the worker and an expired lease, the first completed failing run prints 'job 1: exit status 1, giving up after 2 attempts'."},
  {"file": "internal/queue/job.go", "line": 73, "problem": "A dependency that finished and was then purged is treated as not done, so jobs added with --after it stay blocked forever with no error.", "evidence": "add true; add --delay 1s --after 1 -- echo hi; work --drain; purge --older-than 0s; sleep 2; work --drain; list shows '2   blocked  0         0/5       echo hi'."},
  {"file": "internal/worker/exec.go", "line": 57, "problem": "The output capture keeps the first 4096 bytes of a run instead of the documented last 4096, losing the end of long output, and TestExecuteLimitsOutput checks only the length so it cannot notice.", "evidence": "A job running 'seq 1 2000; echo FINAL-ERROR' has stored output ending in '1040' and '104'; the suite passes with either the head or the tail kept."},
  {"file": "internal/queue/queue.go", "line": 76, "problem": "List returns jobs in id order and nothing sorts them, so 'jobq list' does not print the highest priority first as the docs and help text say.", "evidence": "Adding a low then a high priority job lists job 1 (-10) above job 2 (10)."},
  {"file": "internal/queue/queue_test.go", "line": 163, "problem": "TestCancelIsSaved cannot fail when Cancel stops saving, because memStore.Load returns the live data pointer rather than a copy.", "evidence": "With Save removed from Cancel, a cancelled job still runs ('job 1: done') and go test ./... exits 0."},
  {"file": "internal/backoff/backoff_test.go", "line": 20, "problem": "TestDelayStaysWithinMax stops at 8 attempts (1280s) and never reaches the one-hour cap, so it passes even when the cap is removed.", "evidence": "With the cap check disabled, Delay(10) returns 1h25m20s and go test ./... exits 0."}
]
```
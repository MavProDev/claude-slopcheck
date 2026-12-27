# Commands

    jobq [--dir DIR] COMMAND [ARGUMENTS]

`--dir` comes before the command. Flags of a command come before its other
arguments. `jobq help COMMAND` prints a short version of what follows.

## add

    jobq add [--priority P] [--delay D] [--attempts N] [--after IDS] [--] PROGRAM [ARGUMENT...]

Adds a job and prints its id. The program is started directly, not through a
shell; for pipes and the like use `sh -c '...'`. It runs in the directory where
`add` was called. Use `--` if there is any doubt where the flags end.

- `--priority`: `low` (-10), `normal` (0), `high` (10) or a number from -100 to
  100. Default: `normal`.
- `--delay`: the earliest start, counted from now.
- `--attempts`: how often the job is run before it is dead. Default: 5.
- `--after`: one id or several with commas. All of them must exist. If one of
  those jobs dies or is cancelled, this one stays blocked while that lasts.

Lengths of time are written like `90s`, `1h30m`, `7d` or `1d12h`.

## list

    jobq list [--all]

Prints one line per job, the highest priority first and older jobs before newer
ones of the same priority. Done and cancelled jobs are left out unless `--all`
asks for them.

The status is `running`, `done`, `dead`, `cancelled`, or one of three kinds of
waiting: `ready`, `delayed` (its time has not come) and `blocked` (a job it
comes after is not done).

## show

    jobq show ID

Prints everything about one job, with the output of its last run at the end.

## work

    jobq work [--drain] [--timeout D]

Runs jobs one at a time and prints a line for each finished run. With `--drain`
it exits when no job is ready, even if some are delayed or blocked. A failing
job does not change the exit status of `work`.

A command that runs longer than `--timeout` (default `10m`) is killed.

## cancel

    jobq cancel ID

Takes a waiting job out of the queue. Jobs in any other state are refused.

## retry

    jobq retry ID

Puts a dead or cancelled job back in the queue. It starts again with zero
attempts used, and any delay it had is dropped.

## purge

    jobq purge [--older-than D] [--dead]

Deletes jobs that were done or cancelled at least that long ago, and prints how
many. The default is `7d`. With `--dead`, dead jobs of that age go too. Waiting
and running jobs are never deleted, and ids are not used again. A job that an
unfinished job comes after is kept.

## Exit status

| status | meaning |
|--------|---------|
| 0 | success |
| 1 | something went wrong |
| 2 | the command line was wrong |
| 3 | there is no job with that id |

# jobq

A small job queue for one machine. Jobs are commands; they are kept in a file,
run one at a time by a worker, and tried again when they fail. There is no
server and nothing to install besides the program itself.

It needs Go 1.24 or later to build, and runs on Linux and macOS.

    go build -o jobq ./cmd/jobq

## Quick start

    $ ./jobq add -- echo hello
    1
    $ ./jobq add --priority high --attempts 3 -- rsync -a photos/ /mnt/backup/
    2
    $ ./jobq add --after 2 -- ./notify "backup finished"
    3
    $ ./jobq work --drain

`work --drain` runs what is ready and exits. Without `--drain` it stays and
waits for more jobs. `jobq show 2` tells how job 2 went and what it printed.

## What it does

- **Priorities.** A worker takes the ready job with the highest priority, and
  the one added first among equals.
- **Retries.** A job that fails is tried again after 10 seconds, then 20, then
  40, and so on up to an hour between attempts. After five attempts it is
  *dead* and stays in the queue until you `retry` or `purge` it.
- **Delays and order.** `--delay 2h` holds a job back; `--after 3,4` starts it
  only when jobs 3 and 4 are done.
- **Several workers.** Start as many `jobq work` processes as you like on the
  same queue. No two of them take the same job.

## Where things are

The queue lives in `.jobq` in the current directory, or wherever `--dir` or
`$JOBQ_DIR` says. If both are given, `--dir` counts.

- [docs/cli.md](docs/cli.md): every command and flag
- [docs/operations.md](docs/operations.md): running workers, stopping, crashes
- [docs/file-format.md](docs/file-format.md): what is in `jobs.json`

## Tests

    go test ./...

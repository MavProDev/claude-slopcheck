# logtidy

Rotates, compresses and prunes log files by size and age. One binary, one
settings file, no daemon: run it from cron or a systemd timer.

Works on Linux and other Unix systems. Needs Go 1.21 or later to build and
nothing besides the standard library.

## Quick start

    go build -o logtidy ./cmd/logtidy

Write a settings file, for example `/etc/logtidy.conf`:

    state = /var/lib/logtidy/state.json

    [defaults]
    keep = 14

    [web]
    path = /var/log/web/*.log
    max_size = 50M
    every = 1d

    [worker]
    path = /srv/worker/worker.log
    mode = copy
    every = 1w
    keep_for = 90d

Then run it, and look at the result:

    logtidy run
    logtidy status

A log is only looked at when logtidy runs. Start it more often than the
shortest `every` in the settings; once an hour is a good choice:

    7 * * * *  root  /usr/local/bin/logtidy run >/dev/null

## Commands

| Command   | Purpose                                            |
|-----------|----------------------------------------------------|
| `run`     | rotate what is due, compress and prune archives    |
| `status`  | show logs and their archives                       |
| `hold`    | protect archives from removal                      |
| `release` | end that protection                                |

`logtidy help` lists the flags.

## More

- [docs/settings.md](docs/settings.md): the settings file
- [docs/archives.md](docs/archives.md): names, compression, pruning and holds

## Development

    go test ./...

`internal/config` reads settings, `internal/rotate` does the work,
`internal/archive` knows the file names, and `internal/state` keeps what has to
survive between runs.

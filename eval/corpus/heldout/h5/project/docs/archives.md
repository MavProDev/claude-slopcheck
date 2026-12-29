# Archives

## Names

`app.log` becomes `app.log.20260314-020700`: the time of the rotation in UTC. A
second rotation within the same second adds a number, as in
`app.log.20260314-020700-2`. Compressed archives end in `.gz`.

An archive keeps the permissions and the modification time of the log it was
made from, whichever mode made it and whether or not it is compressed. When
logtidy runs as root it keeps the owner too.

## Order of work

For each log, a run rotates first, then compresses, then prunes. `keep_total`
therefore counts compressed sizes.

## Pruning

The age of an archive is the time since its rotation, as given by its name.
`keep`, `keep_for` and `keep_total` can be combined. `keep_total` alone never
removes the newest archive, even if that one is above the limit by itself.

Pruning happens on every run, also when the log isn't due. Archives of a log that
no longer exists are left alone.

## Holds

`logtidy hold` protects an archive that is still needed, for an investigation
for example:

    logtidy status
    logtidy hold /var/log/web/access.log.20260314-020700

A held archive is never removed by a later run, whichever limits it exceeds,
until `logtidy release` is called for it. `status` marks it as held. Held
archives are not counted for `keep` and `keep_total`.

Holds are kept in the state file. If that file is lost, so are the holds.

## Running twice

`run`, `hold` and `release` take a lock beside the state file. If another logtidy
has it, they stop at once with exit status 1. `status` doesn't need the lock.

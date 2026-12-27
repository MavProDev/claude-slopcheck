# Snapshots

`tiercfg save` writes the merged settings and their sources to
`.tiercfg-snapshot.json`. Later, `tiercfg diff` shows what is different now:

```
$ tiercfg diff
~ db.password: changed (secret)
+ log.file
~ server.host: same value, from shop.local.json instead of shop.json
~ server.port: 8080 -> 9000
```

`+` is a setting that had no value before and `-` is one that has none now. The
exit code is 1 when there is a difference and 0 when there is none, so `diff`
can be used in a deploy script.

The values of settings that are masked on screen are not in the file. It holds a
salted fingerprint of each, which is enough to see that a secret has changed. The file
can only be read by its owner.

## Accepting part of a change

`tiercfg save --only server` updates the settings in the group `server`.
Everything outside the group is still compared with the save before, so `diff`
goes on reporting exactly the other differences. If there is no snapshot yet,
the new one contains only that group.

Use `--snapshot <file>` to keep more than one snapshot.

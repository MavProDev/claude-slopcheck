# Layers, files and references

## Files

Without `--config`, these files are read from the working directory if they
exist, weakest first: `<name>.json`, `<name>.ini`, `<name>.local.json`,
`<name>.local.ini`. With `--config`, only the given files are read, in the given
order, and each must exist.

JSON files can be nested (`{"server": {"port": 80}}`) or flat
(`{"server.port": 80}`) and can have `//` and `/* */` comments.

INI files use `[section]` headers for groups. A comment is a line that starts
with `#` or `;`; in the middle of a line these are part of the value. Quotes
around a value are removed.

```ini
[server]
port = 80
```

### extends

A file can build on others with `extends`, a name or a list of names relative to
that file. They are read first, so the file itself wins. A file that is reached
more than once is read once, in the first place. Files that extend each other in
a circle are an error.

### Adding and removing

A higher layer replaces a list. To add to it, put `+` after the name:

```json
{ "tags+": ["eu"] }
```

In JSON, `null` drops what the layers below have set and brings back the
default. On a group it does so for every setting in the group.

## Environment

The variable for `server.maxBody` in an application named `shop` is
`SHOP_SERVER__MAX_BODY`: two underscores between levels, one between words.
Variables that match no setting are ignored.

## Flags

`--server.port 80` and `--server.port=80` are the same. A boolean flag needs no
value, and `--no-<setting>` turns it off. A list flag can be repeated to collect
several items; for other settings the last one wins. `--tags+ eu` adds to the
list from the layers below. On the command line these go after `--`:

```
tiercfg show -- --server.port 80 --tags+ eu
```

## References

`${db.host}` in a text or in an item of a list is replaced by the value of that
setting after all layers are merged, so it doesn't matter which layer sets it.
Write `$${` for a literal `${`. It is an error to refer to a list, to a setting
that has no value, or in a circle.

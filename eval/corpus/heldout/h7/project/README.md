# tiercfg

Merges the settings of an application from four places, checks them against a
schema and tells you where each value came from. It is a library and a command
line, for Node 20 or later, with no dependencies.

From weakest to strongest:

1. defaults in the schema
2. settings files (`.json`, `.ini`)
3. environment variables
4. flags

## Command line

There is a small example to try:

```
$ cd examples
$ node ../bin/tiercfg.js show
server.host = localhost
server.port = 8080
db.host = db.internal
db.password = ******
db.url = ******
tags = web, eu

$ node ../bin/tiercfg.js explain server.port -- --server.port 9000
server.port = 9000
    defaults             3000
    shop.json            8080
  > flags --server.port  "9000"
  Port to listen on
  variable: SHOP_SERVER__PORT
```

The steps marked `>` make up the final value.

| Command | What it does |
| --- | --- |
| `show [prefix]` | prints the merged settings, as JSON with `--json` |
| `get <setting>` | prints one value |
| `explain [setting]` | shows the layers that touched a setting |
| `check` | validates; lists all invalid settings in one run, not only the first |
| `save`, `diff` | remember the settings and compare later, see [snapshots](docs/snapshots.md) |

`tiercfg help` lists the options. A settings file or schema that cannot be read
or parsed ends the command right away.

Exit codes: 0 when all is well, 1 when the settings are invalid or cannot be read,
`diff` found something or `get` has nothing to print, 2 when the command line is
wrong or `diff` has no snapshot to compare with.

## Library

```js
const { load } = require("tiercfg");

const config = load({ schema: "tiercfg.schema.json", argv: process.argv.slice(2) });
config.get("server.port");      // 8080
config.explain("server.port");  // { value, source, history }
config.toObject();              // { server: { host, port }, ... }
```

Options of `load`:

- `schema`: a file name or the schema as an object. Default `tiercfg.schema.json`.
- `files`: settings files, weakest first. Without it they are searched, see
  [layers](docs/layers.md).
- `env`: default `process.env`.
- `argv`: flags for the settings. Default none.
- `cwd`: the directory everything is relative to. Default the current one.
- `strict`: unknown settings in files are errors, not warnings.

`load` throws a `ConfigError` with a `problems` list when the settings are not
valid, and a `UsageError` for a flag it cannot read. Unknown settings in files
end up in `config.warnings`.

`config.get` returns secrets in the clear. `config.explain` masks them, and so
does `config.toObject({ mask: true })`.

A long-running process can call `config.reload()`. It reads the files and the
environment again and returns a new `Config`; the old one stays as it was.

## More

- [The schema](docs/schema.md)
- [Layers, files and references](docs/layers.md)
- [Snapshots](docs/snapshots.md)

Run the tests with `npm test`.

**The project mostly works, but not everything its docs promise.** All 28 tests pass on Node v22.24.0, and the README's `show` and `explain` examples print exactly what is documented. I still reproduced four clear bugs through the real CLI and library, plus three smaller ones. The test suite covers none of them.

**What I ran and saw working**
- Flags override files and defaults, and repeated `+` flags add to lists.
- `--no-<setting>` works, and so does the `$${` escape.
- Secrets are masked in `show`, `get`, `explain` and JSON output, also through references.
- Circular references and references to lists are reported.
- A plain `save` followed by `diff` is quiet.
- The exit codes I tried match the docs, apart from the crash in item 7.

**What is broken**
1. `save --only` makes every secret outside the group show as changed, so a deploy script using `diff` fails for no reason.
2. Adding to a list with `+` changes the schema's own default. `reload()` keeps growing the list, and `null` no longer restores the default.
3. A setting that refers to a `path` setting gets the raw relative text. It can point to a different directory from the path itself.
4. `check` hides invalid values whenever there is also a reference problem, or an unknown setting with `--strict`.
5. Smaller problems:
   - An empty number becomes 0.
   - JSON syntax errors can print a secret.
   - A damaged snapshot crashes `diff`.

I did not change any project files. My reproduction script is `/runs/r859a0e6d/temp/probe.js`; run it with `node`. Its fixture folders, `w0` onwards, are beside it.

An earlier version of the script included an `rm` of one of my own temp fixtures. The safety check blocked it and it never ran, so I rewrote the script without any deletion.

```json
[
  {
    "file": "src/snapshot.js",
    "line": 46,
    "problem": "`save --only` creates a new salt but keeps the old fingerprints of secrets outside the group, so the next `diff` reports every such secret as changed although nothing changed.",
    "evidence": "With the examples files: `save`, `diff` (no output, exit 0), `save --only server`, then `diff` prints `~ db.password: changed (secret)` and `~ db.url: changed (secret)` with exit 1. docs/snapshots.md says diff goes on reporting exactly the other differences."
  },
  {
    "file": "src/merge.js",
    "line": 46,
    "problem": "Appending to a list pushes into the array returned by toList, which is the schema's own default array, so defaults are permanently changed: reload() accumulates items, later loads are polluted and a null reset does not restore the default.",
    "evidence": "Default [\"web\"] with argv `--tags+ eu`: load gives [web,eu], reload [web,eu,eu], second reload [web,eu,eu,eu]; a fresh load of the same schema object without flags also gives [web,eu,eu,eu]. CLI: a.json `tags+:[eu]` and a.local.json `tags:null` gives `tags = web, eu` although explain marks only defaults [\"web\"] as live."
  },
  {
    "file": "src/interpolate.js",
    "line": 40,
    "problem": "References are filled with the raw value before path settings are made absolute, so a setting that refers to a relative path gets relative text or resolves it against the wrong file's directory.",
    "evidence": "conf/base.json sets dir=\"logs\"; a.json extends it and sets file=\"${dir}/a.log\", msg=\"in ${dir}\". `show` prints dir = .../w3/conf/logs but file = .../w3/logs/a.log and msg = in logs. docs/schema.md promises the containing file's directory also for a setting that refers to it."
  },
  {
    "file": "src/index.js",
    "line": 80,
    "problem": "load throws on merge, strict or reference problems before validate runs, so `check` does not list all invalid settings in one run as documented.",
    "evidence": "a.json {\"port\":\"bad\",\"url\":\"${msg}\"} with required `need` missing: `check` prints only `url: refers to msg, which is not set`. With {\"port\":\"bad\",\"zzz\":1}, `check --strict` prints only `zzz: unknown setting`; the bad port and missing `need` are omitted both times."
  },
  {
    "file": "src/validate.js",
    "line": 14,
    "problem": "Empty or whitespace-only text is accepted as the number 0 because Number(\"\") is 0, so a blank environment variable silently overrides the real value instead of being an error.",
    "evidence": "`A_PORT=\"\" tiercfg get port` and `A_PORT=\"  \" tiercfg get port` both print 0 with exit 0; the default is 1."
  },
  {
    "file": "src/formats.js",
    "line": 19,
    "problem": "A JSON syntax error passes on Node's message, which quotes the surrounding file text and can print a secret in the clear.",
    "evidence": "a.json `{\"need\":\"x\",\"pw\":hunter2}` with pw marked secret: `check` prints `a.json: Unexpected token 'h', ...\":\"x\",\"pw\":hunter2}\" is not valid JSON`."
  },
  {
    "file": "src/snapshot.js",
    "line": 38,
    "problem": "readSnapshot checks only the version, so a damaged snapshot without `settings` crashes `diff` with a stack trace instead of a clear error (minor).",
    "evidence": "With .tiercfg-snapshot.json containing {\"version\":1}, `diff` ends with `TypeError: Cannot convert undefined or null to object` at compareSnapshot (snapshot.js:87)."
  }
]
```
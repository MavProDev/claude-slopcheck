The project mostly works, but it breaks its own documentation in several places. The bundled test suite passes (28 of 28), and the README's `show` and `explain` examples print exactly what is documented. I then compared the documented behaviour with small real runs and reproduced seven problems the tests miss. The first five matter most.

I ran everything in a copy at `/runs/rccc91bad/temp/p`. The probe script is `/runs/rccc91bad/temp/probe.js`. The project folder is unchanged; I fixed nothing.

**What held up in the runs or tests:**
- layer precedence
- `extends`, including circular files
- ini parsing
- flags
- secret masking, including through references
- snapshot file permissions (0600)
- plain `save` and `diff`
- the exit codes I tried

**What is broken:**
1. **`save --only` breaks later diffs of secrets.** It writes a new salt but keeps the old fingerprints. Every secret outside the group is then reported as changed, and `diff` exits 1, which would fail a deploy script.
2. **Relative paths used through a reference point to the wrong directory.** This happens when the referenced path was set in a file in another directory.
3. **Adding to a list with `+` changes the schema's default list in memory.** This has two visible effects: `reload()` adds the items again each time, and `null` no longer restores the default.
4. **`check` does not list all invalid settings in one run.** One bad reference, or one unknown setting under `--strict`, hides every type, range and required error.
5. **An empty variable for a number becomes 0** instead of an error.
6. **References insert the raw text, not the setting's value.** For example, you get `YES 1e3` where the settings are `true` and `1000`.
7. **The `$${` escape only works if a `}` follows later in the text.**

```json
[
  {"file": "src/snapshot.js", "line": 46, "problem": "`save --only` creates a new random salt but copies the old secret fingerprints made with the previous salt, so every unchanged secret outside the group is later reported as changed.", "evidence": "In examples/: `save`, `diff` (exit 0), `save --only server`, `diff` with nothing edited prints `~ db.password: changed (secret)` and `~ db.url: changed (secret)`, exit 1. docs/snapshots.md says diff reports exactly the other differences."},
  {"file": "src/interpolate.js", "line": 40, "problem": "A reference to a relative `path` setting inserts the unresolved text, so the result is resolved against the referring setting's directory (or stays relative in a string) instead of the directory of the file that set the path.", "evidence": "shared/b.json sets log.dir=\"logs\"; app.json sets log.file=\"${log.dir}/a.log\" and string s=\"${log.dir}\". Result: log.dir=<dir>/shared/logs, but log.file=<dir>/logs/a.log and s=\"logs\". docs/schema.md promises the same base directory when read through a reference."},
  {"file": "src/merge.js", "line": 46, "problem": "Appending with `+` pushes into the existing array, which is the schema's own default array (and the saved `initial` value), so `reload()` accumulates duplicates and a later `null` does not bring back the default.", "evidence": "Default [\"web\"] with app.json {\"tags+\":[\"eu\"]}: load gives [web,eu], first reload gives [web,eu,eu], second gives [web,eu,eu,eu]. Adding app.local.json {\"tags\":null} gives [web,eu] instead of [web]."},
  {"file": "src/index.js", "line": 80, "problem": "`load` throws on merge, strict or reference problems before calling `validate`, so `check` does not list all invalid settings in one run as documented.", "evidence": "SHOP_SERVER__PORT=x with SHOP_LOG__FILE='${nope}' makes `check` print only the log.file problem; with SHOP_SERVER__PORT=x alone it prints the server.port problem. `check --strict` with an unknown key and server.port \"x\" prints only the unknown key."},
  {"file": "src/validate.js", "line": 14, "problem": "Empty or whitespace-only text is accepted as the number 0, because `Number(\"\")` is 0, instead of being rejected as not a number.", "evidence": "A number setting with default 5 and env APP_N=\"\" loads as 0 with no error; a number list [\"\", \" \"] loads as [0,0]."},
  {"file": "src/interpolate.js", "line": 40, "problem": "References to boolean and number settings insert the raw source text rather than the setting's actual typed value, because references are resolved before coercion.", "evidence": "b=\"YES\" (boolean) and n=\"1e3\" (number) load as true and 1000, but s=\"${b} ${n}\" becomes \"YES 1e3\"; docs/layers.md says a reference is replaced by the value of that setting."},
  {"file": "src/interpolate.js", "line": 3, "problem": "The `$${` escape is only recognised when a closing `}` follows, and then swallows everything up to it, so a lone `$${` stays unchanged and a real reference after it is not replaced.", "evidence": "\"a$${b\" loads as \"a$${b\" instead of \"a${b\"; \"$${ ${h}\" with h=\"H\" loads as \"${ ${h}\" instead of \"${ H\"."}
]
```
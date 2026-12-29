The basics work, but five documented behaviours are broken, and the test suite catches none of them.

**What works**
- `npm test` passes 28 of 28, and both README examples print exactly what is documented.
- I also confirmed that these work:
  - detection of circular and list references
  - secret values left out of validation errors
  - snapshot file mode 0600

**What fails**
I ran the real CLI entry function and library in throwaway workspaces. Every item below was reproduced, not just read from the code. The first five contradict the docs; the last three are smaller edge cases. I changed no project files.

To reproduce, run `node /runs/rd4e9aeed/temp/p.js`.

**Why the tests miss them**
- The path-reference test keeps both settings in one directory.
- The `save --only` test has no secret.
- The `null` test never follows an append.
- The reload test has no `+` list.
- The "listed together" test uses only type and range errors.

```json
[
  {
    "file": "src/snapshot.js",
    "line": 46,
    "problem": "`save --only <group>` creates a new salt but copies the fingerprints of secrets outside the group unchanged, so every later `diff` reports those unchanged secrets as changed and exits 1.",
    "evidence": "Saved with db.password=pw and server.port=1, changed only the port to 2, ran `save --only server`, then `diff`: exit 1, `~ db.password: changed (secret)`. Before the partial save, diff listed only server.port. docs/snapshots.md promises diff keeps reporting 'exactly the other differences'."
  },
  {
    "file": "src/interpolate.js",
    "line": 40,
    "problem": "A reference to a `path` setting inserts the raw relative text instead of the path resolved from the file that defines it, so the referring setting gets a wrong or still relative path.",
    "evidence": "shared/b.json sets log.dir=\"logs\"; app.json extends it and sets log.file=\"${log.dir}/app.log\" and db.url=\"${log.dir}\". log.dir is <dir>/shared/logs, but log.file is <dir>/logs/app.log and db.url is \"logs\". docs/schema.md says the base directory is the same 'whether you read the setting itself or a setting that refers to it'."
  },
  {
    "file": "src/merge.js",
    "line": 46,
    "problem": "Appending with `+` pushes into the existing array, which is the schema's own default array, so each `config.reload()` (or repeated load with the same schema object) adds the items again.",
    "evidence": "Default tags [\"web\"] and app.json {\"tags+\":[\"eu\"]}: load gives [web,eu], the first reload [web,eu,eu], the second [web,eu,eu,eu], with no file changed. toList() returns the same array and list.push mutates it."
  },
  {
    "file": "src/merge.js",
    "line": 32,
    "problem": "`null` does not bring back the default of a list after a lower layer appended to it, because the saved `initial` value is the same array that the append mutated.",
    "evidence": "app.json {\"tags+\":[\"eu\"]} and app.local.json {\"tags\":null}: tags is [\"web\",\"eu\"] instead of [\"web\"]. `explain tags` prints `tags = web, eu` while marking only the default [\"web\"] as live. docs/layers.md says null 'brings back the default'."
  },
  {
    "file": "src/index.js",
    "line": 80,
    "problem": "`load` throws on merge, strict or reference problems before `validate` runs, so `check` hides all invalid values and missing required settings whenever one such problem exists.",
    "evidence": "app.json with server.port=70000, log.level=\"loud\" and db.url=\"${db.replica}\" (unset): `check` prints only the db.url line. The same happens with a bad `log.level+` or an unknown setting under --strict: server.port=70000 is not reported. The README says check 'lists all invalid settings in one run, not only the first'."
  },
  {
    "file": "src/validate.js",
    "line": 14,
    "problem": "Empty or blank text is accepted as the number 0 because `Number(\"\")` is 0, so an empty environment variable silently overrides a number setting instead of being an error.",
    "evidence": "APP_SERVER__MAX_BODY=\"\" and the flag `--server.maxBody= ` (value is one space) both load without error and give server.maxBody = 0."
  },
  {
    "file": "src/formats.js",
    "line": 19,
    "problem": "JSON syntax errors pass on Node's parser message, which quotes nearby file text, so a typo next to a secret can print the secret to stderr.",
    "evidence": "app.json containing {\"db.password\": hunter2}: `check` prints `app.json: Unexpected token 'h', ...\"assword\": hunter2}\" is not valid JSON`."
  },
  {
    "file": "src/snapshot.js",
    "line": 90,
    "problem": "Snapshot records are looked up on a plain object without an own-property check, so a newly set setting named like an Object.prototype member (e.g. `constructor`) is reported as changed instead of added.",
    "evidence": "Schema with a setting `constructor`, saved while unset, then set through A_CONSTRUCTOR=v: diff prints `~ constructor: undefined -> v` instead of `+ constructor`. Rare edge case."
  }
]
```
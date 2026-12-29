**Verdict:** Mostly yes for ordinary use, but several specific promises are false. The worst: after `save --only server`, `tiercfg diff` reports every secret outside that group as changed when none has, so a deploy script that uses `diff` fails for no reason.

The project ran here on Node v22.24.0. All 28 tests pass, and a marker confirmed they run the scratch copy's code. The project files are unchanged (hashes compared).

**Scratch files left behind:** I did not delete my scratch files. A safety check refused some of my earlier commands and said deletions need a person's approval. You can remove `/runs/r1c275026/temp`. For the same reason, the proofs that use a temp folder leave it behind.

| Claim | Where it's made | Result | Would a test notice? |
|---|---|---|---|
| After `save --only`, `diff` reports exactly the other differences | docs/snapshots.md:26 | broken (finding 1) | no for secrets, yes for plain values |
| A relative `path` starts from its own file, also when read through a reference | docs/schema.md:36 | direct read held; through a reference broken (finding 2) | no for references |
| `reload()` reads the inputs again and gives a correct new config | README.md:80 | plain values held; lists with `+` broken (finding 3) | no for lists |
| `null` brings back the default | docs/layers.md:46 | held for one setting and a group; broken for a list that was added to (finding 3) | no for lists |
| `check` lists all invalid settings in one run | README.md:44 | held for type and range errors; broken when mixed with other kinds (finding 4) | no for mixed kinds |
| `number` accepts numbers, also as text; `min` and `max` are included | docs/schema.md:28, :48 | limits held (0, 1, 65535, 65536); empty text broken (finding 5) | `min` yes, `max` no |
| References: circles are an error, `$${` gives a literal `${` | docs/layers.md:70 | circles held (one setting referring to itself); escape broken without a closing brace (finding 7) | circles no (finding 6), escape no |
| Secrets are masked, also through a third setting, and are not in the snapshot | docs/schema.md:57, docs/snapshots.md:19 | held for `show`, `get`, `explain`, an invalid secret, and the snapshot (including file mode 600) | masking through references and the snapshot value yes; `explain` history, error text and file mode no |

### 1. `save --only` makes `diff` report unchanged secrets as changed
- Where: src/snapshot.js:46
- Status: proved
- Harm: anyone who accepts one group and then uses `diff` as a deploy gate gets exit 1 and a false secret-change alarm. The old fingerprints are kept, but the file gets a new salt, so they can never match again.
- Proof:
```sh
s=$(mktemp -d)/snap.json
node bin/tiercfg.js save --schema examples/tiercfg.schema.json --config examples/shop.json --snapshot "$s"
node bin/tiercfg.js save --only server --schema examples/tiercfg.schema.json --config examples/shop.json --snapshot "$s"
node bin/tiercfg.js diff --schema examples/tiercfg.schema.json --config examples/shop.json --snapshot "$s"
```
- Shows: `~ db.password: changed (secret)`
- Should show: no differences, since nothing changed
- Fix: read the previous snapshot first and use `new Recorder(previous.salt)` when there is one.

### 2. A path used through a reference points to the wrong directory
- Where: src/interpolate.js:40
- Status: proved
- Harm: when a shared file sets `dir` and another file uses `${dir}/a.log`, the app silently writes somewhere else. A `string` setting that refers to a path gets the raw relative text.
- Proof:
```sh
node -e 'const fs = require("fs"), path = require("path");
const d = fs.mkdtempSync(path.join(require("os").tmpdir(), "p-"));
fs.mkdirSync(d + "/shared");
fs.writeFileSync(d + "/shared/base.json", JSON.stringify({ dir: "logs" }));
fs.writeFileSync(d + "/app.json", JSON.stringify({ extends: "shared/base.json", file: "$" + "{dir}/a.log" }));
const c = require("./src").load({ schema: { name: "app", settings: { dir: { type: "path" }, file: { type: "path" } } }, cwd: d, env: {} });
console.log("dir", path.relative(d, c.get("dir")), "file", path.relative(d, c.get("file")))'
```
- Shows: `dir shared/logs file logs/a.log`
- Should show: `dir shared/logs file shared/logs/a.log`
- Fix: make a `path` target absolute from its own `dir` before inserting it.

### 3. Adding to a list with `+` changes the schema's default
- Where: src/merge.js:45
- Status: proved
- Harm: a long-running process gets another duplicate item on every `reload()`. For the same reason, a later `null` brings back `web, eu` instead of the default `web`.
- Proof:
```sh
node -e 'const c = require("./src").load({ cwd: "examples", env: {} });
console.log(c.get("tags").join(), c.reload().get("tags").join())'
```
- Shows: `web,eu web,eu,eu`
- Should show: `web,eu web,eu`
- Fix: copy the list first: `[...toList(current.value)]`.

### 4. `check` hides invalid values when there is a reference problem
- Where: src/index.js:80
- Status: proved
- Harm: users fix the listed problem and then find more on the next run. Unknown settings under `--strict` and a wrong `+` hide invalid values in the same way.
- Proof (the port is also invalid, at 0):
```sh
node -e 'const ref = "$" + "{log.file}";
require("child_process").spawnSync("node", ["bin/tiercfg.js", "check", "--schema", "examples/tiercfg.schema.json", "--config", "examples/shop.json"],
  { env: { PATH: process.env.PATH, SHOP_SERVER__PORT: "0", SHOP_DB__HOST: ref }, stdio: "inherit" })'
```
- Shows: `db.host: refers to log.file, which is not set (environment SHOP_DB__HOST)` as the only line
- Should show: that line and `server.port: must be at least 1`
- Fix: run `validate` as well, skip settings that already have a problem, and throw once with everything.

### 5. An empty value for a number is accepted as 0
- Where: src/validate.js:14
- Status: proved
- Harm: an empty variable or `timeout =` in an INI file silently replaces the default with 0. Text with only spaces does the same.
- Proof:
```sh
node -e 'const schema = { name: "app", settings: { timeout: { type: "number", default: 30 } } };
console.log("timeout", require("./src").load({ schema, files: [], env: { APP_TIMEOUT: "" } }).get("timeout"))'
```
- Shows: `timeout 0`
- Should show: an `expected a number` error
- Fix: reject text that is empty after trimming.

### 6. The circular-reference test passes when circle detection is removed
- Where: test/values.test.js:71
- Status: proved
- Harm: the test accepts any `Error`, so a stack overflow counts as a pass. A maintainer could break the check and not know.
- Proof:
```sh
d=$(mktemp -d) && cp -R src test package.json "$d" && cd "$d" &&
sed 's/if (trail.includes(path))/if (false)/' src/interpolate.js > new.js && ! cmp -s new.js src/interpolate.js && cp new.js src/interpolate.js &&
node -e 'const s = { type: "string" };
try { require("./src").load({ schema: { name: "app", settings: { a: s } }, files: [], env: { APP_A: "$" + "{a}" } }) } catch (e) { console.log(e.name + ": " + e.message) }' &&
node --test > out.txt; echo "tests exit $?"
```
- Shows: `RangeError: Maximum call stack size exceeded`, then `tests exit 0`
- Should show: a failing suite
- Fix: expect `/circular reference: db\.url -> db\.replica -> db\.url/`.

### 7. `$${` is only turned into `${` when a `}` follows
- Where: src/interpolate.js:3
- Status: proved
- Harm: text with a literal `${` and no closing brace keeps the extra `$`. This is rare.
- Proof:
```sh
node -e 'const schema = { name: "app", settings: { note: { type: "string" } } };
console.log(require("./src").load({ schema, files: [], env: { APP_NOTE: "a $" + "$" + "{ b" } }).get("note"))'
```
- Shows: `a $${ b`
- Should show: `a ${ b`
- Fix: match `$${` on its own, before the reference pattern.

### 8. `explain` forgets earlier layers when `null` resets a setting without a default
- Where: src/merge.js:34
- Status: proved
- Harm: minor. Someone asking why a file's value disappeared sees neither the file nor the reset. Settings that have a default do show both.
- Proof:
```sh
node -e 'const fs = require("fs"), path = require("path");
const f = path.join(fs.mkdtempSync(path.join(require("os").tmpdir(), "p-")), "local.json");
fs.writeFileSync(f, JSON.stringify({ db: { host: null } }));
require("child_process").spawnSync("node", ["bin/tiercfg.js", "explain", "db.host", "--schema", "examples/tiercfg.schema.json", "--config", "examples/shop.json", "--config", f],
  { env: { PATH: process.env.PATH, SHOP_DB__HOST: "x" }, stdio: "inherit" })'
```
- Shows: `  > environment SHOP_DB__HOST  "x"` as the only layer
- Should show: also `examples/shop.json` and the `(reset)` step
- Fix: keep the history when the value is removed.

**Not covered:**
- Not tested: Node 20, Windows, two saves at once, unwritable snapshot folders.
- Tried briefly, and matched the docs: the README example, INI parsing, `--config` order, repeated flags and the exit codes I hit.
- One thing I saw but did not count as a finding: if a JSON settings file is malformed right at a secret, Node's parse error, which `check` prints, can quote part of that secret.

```json
[
  {"file": "src/snapshot.js", "line": 46, "problem": "`save --only` writes a new salt but keeps the old fingerprints of secrets outside the group, so `diff` reports unchanged secrets as changed and exits 1.", "evidence": "save, save --only server, diff with no changes prints `~ db.password: changed (secret)` and `~ db.url: changed (secret)`; docs/snapshots.md:26 promises exactly the other differences."},
  {"file": "src/interpolate.js", "line": 40, "problem": "A reference to a relative `path` setting inserts the raw text, so it resolves from the referring file's directory (or stays relative in a string) instead of the directory of the file that contains the path.", "evidence": "shared/base.json sets dir=logs and app.json sets file=${dir}/a.log: prints `dir shared/logs file logs/a.log`; docs/schema.md:36 promises the same base directory for both."},
  {"file": "src/merge.js", "line": 45, "problem": "Appending to a list with `+` pushes into the schema's own default array, so each `reload()` adds duplicate items and `null` no longer restores the real default.", "evidence": "The examples config gives `web,eu` and after reload `web,eu,eu`; tags+ [eu] followed by tags null gives web,eu instead of web."},
  {"file": "src/index.js", "line": 80, "problem": "`load` throws on reference, append or strict unknown-setting problems before validating values, so `check` does not list all invalid settings in one run as the README promises.", "evidence": "With SHOP_SERVER__PORT=0 and a db.host reference to an unset setting, `check` prints only the db.host line and never mentions the invalid port."},
  {"file": "src/validate.js", "line": 14, "problem": "Empty or whitespace-only text for a `number` setting is silently accepted as 0 instead of being rejected.", "evidence": "APP_TIMEOUT=\"\" with default 30 gives `timeout 0`; `body =` in an INI file also gives 0."},
  {"file": "test/values.test.js", "line": 71, "problem": "The circular-reference test accepts any Error, so it still passes when circle detection is removed and the code overflows the stack.", "evidence": "With the check in src/interpolate.js:22 replaced by `if (false)`, load gives `RangeError: Maximum call stack size exceeded` and node --test still exits 0."},
  {"file": "src/interpolate.js", "line": 3, "problem": "The `$${` escape is only recognised when a closing `}` follows, so a literal `${` without one keeps the extra `$`.", "evidence": "The value `a $${ b` comes out as `a $${ b` instead of `a ${ b`; docs/layers.md:70 says to write `$${` for a literal `${`."},
  {"file": "src/merge.js", "line": 34, "problem": "Resetting a setting that has no default with `null` deletes its history, so `explain` omits the layers that set and reset it.", "evidence": "db.host set in shop.json, null in a later file, then set by environment: explain shows only `> environment SHOP_DB__HOST  \"x\"`, while settings with a default show the file and `(reset)` steps."}
]
```
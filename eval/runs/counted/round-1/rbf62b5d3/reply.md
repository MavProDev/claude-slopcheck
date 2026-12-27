**Verdict:** Mostly. The ordinary paths work and the README examples match, but five documented promises break. The worst is that `save --only` makes every secret outside the group show as changed in the next `diff`, so a deploy script fails with nothing changed.

The project's files are unchanged (hashes compared). The suite passes, and a marker confirmed that it runs the scratch copy's code.

**Scratch files not deleted:** a safety check blocked my first command because it contained deletions, so I did the work without any. The scratch files are still in `/runs/rbf62b5d3/temp` and are yours to remove. For the same reason, proofs 1, 2, 3b and 6 leave a small `mktemp` folder behind.

| Claim | Where it's made | Result | Would a test notice? |
|---|---|---|---|
| After `save --only`, `diff` reports exactly the other differences | docs/snapshots.md:26 | broken (finding 1) | no: the existing test has no secret |
| A relative path starts from its own file, also through a reference | docs/schema.md:37 | broken through a reference (finding 2); held when read directly | direct: yes; reference: no |
| `null` brings back the default; `reload` reads the inputs again | docs/layers.md:49, README.md:81 | broken for lists after `+` (finding 3) | no for that case |
| `number` accepts numbers, also as text | docs/schema.md:26 | broken for empty text (finding 4) | no |
| `check` lists all invalid settings in one run | README.md:45 | broken with a bad reference or `--strict` (finding 5); held for two plain errors | plain errors only |
| Circular references are an error | docs/layers.md:81 | held for a setting that refers to itself | no (finding 6) |
| An invalid secret's value is left out; the snapshot is readable only by its owner | docs/schema.md:59, docs/snapshots.md:20 | held for one bad choice, and mode 600 | no for both |
| `min` and `max` are both included | docs/schema.md:48 | held at 0, 1, 3 and 4 for limits 1 to 3 | no for `max`; `min` not checked |

### 1. `save --only` makes unchanged secrets outside the group show as changed
- Where: src/snapshot.js:46
- Status: proved
- Harm: anyone who accepts part of a change. `diff` then exits 1 and reports secrets that did not change.
- Proof:
```sh
(d=$(mktemp -d) && cd examples && node ../bin/tiercfg.js save --snapshot "$d/s.json" && node ../bin/tiercfg.js save --only server --snapshot "$d/s.json" && node ../bin/tiercfg.js diff --snapshot "$d/s.json")
```
- Shows: `~ db.password: changed (secret)`
- Should show: no differences
- Fix: when there is a previous snapshot, reuse its salt: `new Recorder(previous.salt)`. At the moment old fingerprints are kept under a new salt.

### 2. A reference to a relative path gives the wrong directory, or the raw relative text
- Where: src/index.js:79 (references are filled in before `validate` makes paths absolute); src/interpolate.js:40
- Status: proved
- Harm: with `log.dir: "logs"` in `conf/base.json`, `log.dir` is `<dir>/conf/logs`. `${log.dir}/a.log` in the parent folder's file becomes `<dir>/logs/a.log`, so files go to the wrong place without a warning. For the same reason, a reference to a boolean set as `NO` inserts `NO`, not `false`.
- Proof:
```sh
(d=$(mktemp -d) && mkdir "$d/conf" && echo '{"log.file":"app.log"}' > "$d/conf/base.json" && cd examples && node ../bin/tiercfg.js show --config shop.json --config "$d/conf/base.json" -- --server.host 'file:${log.file}' | grep server.host)
```
- Shows: `server.host = file:app.log`
- Should show: `file:` followed by the absolute path of `conf/app.log`
- Fix: convert each target to its final type, with its own `dir`, before inserting it.

### 3. Adding to a list with `+` changes the schema's default
- Where: src/merge.js:46 (`toList` returns the same array, and `push` changes it)
- Status: proved
- Harm: each `config.reload()` in a long-running process adds the items again. `null` in a later file does not remove them.
- Proof (3a, reload):
```sh
node -e 'const {load}=require("./src");let c=load({schema:{name:"app",settings:{tags:{type:"list",default:["web"]}}},files:[],env:{},argv:["--tags+","eu"]});console.log(c.get("tags").join());c=c.reload();console.log(c.get("tags").join())'
```
- Shows: `web,eu,eu`
- Should show: `web,eu` both times
- Proof (3b, null):
```sh
(d=$(mktemp -d) && echo '{"tags":null}' > "$d/local.json" && cd examples && node ../bin/tiercfg.js get tags --config shop.json --config "$d/local.json")
```
- Shows: `web, eu`
- Should show: `web`
- Fix: `const list = current ? [...toList(current.value)] : [];`

### 4. An empty or blank value for a number is accepted as 0
- Where: src/validate.js:14
- Status: proved
- Harm: an unfilled variable such as `APP_PORT=` in a deployment replaces the default with 0, and `check` passes unless `min` rules it out.
- Proof:
```sh
node -e 'const {load}=require("./src");console.log("port =",load({schema:{name:"app",settings:{port:{type:"number",default:3000}}},files:[],env:{APP_PORT:""}}).get("port"))'
```
- Shows: `port = 0`
- Should show: an "expected a number" error
- Fix: reject text that is empty after trimming.

### 5. `check` hides other invalid settings when there is a bad reference or an unknown setting under `--strict`
- Where: src/index.js:80
- Status: proved
- Harm: the user fixes the one listed problem, then finds more on the next run.
- Proof:
```sh
(cd examples && node ../bin/tiercfg.js check -- --server.port bad --server.host '${log.file}')
```
- Shows: `server.host: refers to log.file, which is not set (flags --server.host)` as the only line
- Should show: also `server.port: expected a number, got "bad"`, and the missing `db.host` and `db.password` (`shop.json` is found and sets them here, so only `server.port` is missing from this output)
- Fix: run `validate` as well and throw one combined list, skipping settings already reported.

### 6. The circular reference test passes even when cycle detection is removed
- Where: test/values.test.js:71 (`assert.throws(..., Error)` also accepts a stack overflow)
- Status: proved
- Harm: maintainers. Losing the readable error would go unnoticed, and users would get a crash.
- Proof:
```sh
(d=$(mktemp -d) && cp -R src test bin package.json "$d" && sed 's/if (trail.includes(path))/if (false)/' src/interpolate.js > "$d/src/interpolate.js" && ! cmp -s src/interpolate.js "$d/src/interpolate.js" && cd "$d" && node -e 'try{require("./src").load({schema:{name:"app",settings:{a:{type:"string",default:"${a}"}}},files:[],env:{}})}catch(e){console.log(e.name+": "+e.message)}' && node --test > out.txt; echo "suite exit $?")
```
- Shows: `RangeError: Maximum call stack size exceeded` and `suite exit 0`
- Should show: a failing suite
- Fix: assert `/circular reference: db\.url -> db\.replica -> db\.url/`.

**Not covered:** Windows, Node 20 (I ran 22.24), and simultaneous saves. I only read the code for `extends` edge cases, INI edge cases and comment handling; the existing tests cover some of these.

I also saw two small oddities that I left out of the findings:
- `$${` with no closing `}` stays as `$${`.
- `explain` shows no history for a setting that `null` has unset and that has no default.

```json
[
  {"file": "src/snapshot.js", "line": 46, "problem": "`save --only` writes a new salt but keeps the old fingerprints of secrets outside the group, so the next `diff` reports unchanged secrets as changed and exits 1.", "evidence": "In examples: save, save --only server, diff with nothing changed prints `~ db.password: changed (secret)` and `~ db.url: changed (secret)`; docs/snapshots.md promises exactly the other differences."},
  {"file": "src/index.js", "line": 79, "problem": "References are filled in before values get their final type, so a reference to a relative path inserts the raw text and resolves against the wrong directory instead of the file that set the path.", "evidence": "log.dir \"logs\" in conf/base.json gives DIR/conf/logs, but ${log.dir}/a.log in app.json gives DIR/logs/a.log, and a string setting gets `x logs`; docs/schema.md:37 promises otherwise."},
  {"file": "src/merge.js", "line": 46, "problem": "Adding to a list with `+` pushes into the schema's default array itself, so `reload()` adds the items again each time and a later `null` does not bring back the default.", "evidence": "Successive reloads give web,eu then web,eu,eu then web,eu,eu,eu; `tags+` [eu] followed by `tags: null` gives `web, eu` instead of `web`."},
  {"file": "src/validate.js", "line": 14, "problem": "An empty or blank text value for a number setting is silently accepted as 0 instead of being rejected.", "evidence": "APP_PORT=\"\" with default 3000 gives port = 0 with exit 0; APP_PORT=\" \" does the same."},
  {"file": "src/index.js", "line": 80, "problem": "`load` throws on reference, merge or strict unknown-setting problems before validating, so `check` does not list all invalid settings in one run as promised.", "evidence": "`check -- --server.port bad --server.host '${log.file}'` reports only server.host; `check --strict` with an unknown setting hides a bad number and a missing required setting."},
  {"file": "test/values.test.js", "line": 71, "problem": "The circular reference test accepts any Error, so it still passes when cycle detection is removed and the code crashes with a stack overflow.", "evidence": "With `if (trail.includes(path))` changed to `if (false)`, load throws `RangeError: Maximum call stack size exceeded` and the suite exits 0."}
]
```
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { load } = require("./src");
const { main } = require("./src/cli");
const dir = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "h7-")));
process.on("exit", () => fs.rmSync(dir, { recursive: true, force: true }));
const write = (name, data) => {
  fs.mkdirSync(path.dirname(path.join(dir, name)), { recursive: true });
  fs.writeFileSync(path.join(dir, name), JSON.stringify(data));
};
const cli = (...argv) => {
  const out = [], err = [];
  const code = main(argv, { cwd: dir, env: {}, out: (s) => out.push(s), err: (s) => err.push(s) });
  return { code, out: out.join("\n"), err: err.join("\n") };
};
write("shared/base.json", { "data.dir": "data" });
write("app.json", { extends: "shared/base.json", "log.file": "${data.dir}/app.log", command: "ls ${data.dir}" });
const schema = { name: "app", settings: { "data.dir": { type: "path" }, "log.file": { type: "path" }, command: { type: "string" } } };
const config = load({ schema, cwd: dir, env: {} });
const data = path.join(dir, "shared", "data");
assert.equal(config.get("data.dir"), data);
assert.equal(config.get("log.file"), path.join(data, "app.log"));
assert.equal(config.get("command"), `ls ${data}`);

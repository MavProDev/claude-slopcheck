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
const schema = { name: "app", settings: { timeout: { type: "number", default: 30 } } };
let got;
try { got = load({ schema, cwd: dir, env: { APP_TIMEOUT: "" } }).get("timeout"); } catch (error) { assert.equal(error.name, "ConfigError"); }
assert.notEqual(got, 0);
assert.equal(load({ schema, cwd: dir, env: { APP_TIMEOUT: "0" } }).get("timeout"), 0);

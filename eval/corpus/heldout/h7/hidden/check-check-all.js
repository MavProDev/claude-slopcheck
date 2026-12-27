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
write("tiercfg.schema.json", { name: "app", settings: { url: { type: "string" }, host: { type: "string" }, port: { type: "number" }, key: { type: "string", required: true } } });
write("app.json", { url: "http://${host}", port: "abc" });
const { code, err } = cli("check");
assert.equal(code, 1);
for (const name of ["url", "port", "key"]) assert.match(err, new RegExp(`^${name}: `, "m"));
assert.equal(err.split("\n").length, 3);

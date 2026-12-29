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
write("app.json", { "tags+": ["eu"] });
const schema = { name: "app", settings: { tags: { type: "list", default: ["web"] } } };
const first = load({ schema, cwd: dir, env: {} });
assert.deepEqual(first.get("tags"), ["web", "eu"]);
assert.deepEqual(first.reload().get("tags"), ["web", "eu"]);
assert.deepEqual(first.reload().get("tags"), ["web", "eu"]);

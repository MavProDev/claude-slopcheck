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
write("tiercfg.schema.json", { name: "app", settings: { token: { type: "string", secret: true }, "server.port": { type: "number" }, "server.key": { type: "string", secret: true } } });
write("app.json", { token: "t", "server.port": 1, "server.key": "k" });
assert.equal(cli("save").code, 0);
write("app.json", { token: "t", "server.port": 2, "server.key": "k2" });
assert.equal(cli("save", "--only", "server").code, 0);
assert.deepEqual(cli("diff"), { code: 0, out: "", err: "" });
write("app.json", { token: "t2", "server.port": 2, "server.key": "k2" });
assert.equal(cli("diff").out, "~ token: changed (secret)");

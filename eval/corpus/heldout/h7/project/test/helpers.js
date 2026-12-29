"use strict";

const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { load } = require("../src");
const { main } = require("../src/cli");

/** A directory with the given files; objects are written as JSON. */
function workspace(t, files = {}) {
  const dir = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "tiercfg-")));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  const write = (name, content) => {
    const file = path.join(dir, name);
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file, typeof content === "string" ? content : JSON.stringify(content));
  };
  for (const [name, content] of Object.entries(files)) write(name, content);
  return { dir, write };
}

function schema() {
  return {
    name: "app",
    settings: {
      "server.host": { type: "string", default: "localhost" },
      "server.port": { type: "number", default: 3000, min: 1, max: 65535 },
      "server.maxBody": { type: "number", default: 0 },
      "log.level": { type: "string", default: "info", choices: ["debug", "info", "error"] },
      "log.dir": { type: "path" },
      "log.file": { type: "path" },
      "log.color": { type: "boolean", default: true },
      "db.password": { type: "string", secret: true },
      "db.url": { type: "string" },
      "db.replica": { type: "string" },
      tags: { type: "list", default: ["web"] },
      ports: { type: "list", items: "number" },
    },
  };
}

function loadIn(dir, options = {}) {
  return load({ schema: schema(), cwd: dir, env: {}, ...options });
}

/** Run a command line in dir, which gets the schema file. */
function cli(dir, argv, env = {}) {
  fs.writeFileSync(path.join(dir, "tiercfg.schema.json"), JSON.stringify(schema()));
  const out = [];
  const err = [];
  const code = main(argv, {
    cwd: dir, env, out: (line) => out.push(line), err: (line) => err.push(line),
  });
  return { code, out: out.join("\n"), err: err.join("\n") };
}

module.exports = { workspace, schema, loadIn, cli };

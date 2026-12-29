"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { workspace, cli } = require("./helpers");

test("show prints text or JSON and masks secrets", (t) => {
  const { dir } = workspace(t, { "app.json": { db: { password: "pw" } } });
  assert.equal(cli(dir, ["show", "db"]).out, "db.password = ******");
  assert.equal(cli(dir, ["show", "db", "--reveal"]).out, "db.password = pw");
  assert.deepEqual(JSON.parse(cli(dir, ["show", "server", "--json"]).out), {
    server: { host: "localhost", port: 3000, maxBody: 0 },
  });
});

test("get prints falsy values and fails for missing ones", (t) => {
  const { dir } = workspace(t);
  assert.deepEqual(cli(dir, ["get", "server.maxBody"]), { code: 0, out: "0", err: "" });
  assert.deepEqual(cli(dir, ["get", "db.url"]), { code: 1, out: "", err: "" });
  assert.equal(cli(dir, ["get", "nope"]).code, 2);
});

test("explain shows every step", (t) => {
  const { dir } = workspace(t, { "app.json": { "tags+": ["eu"] } });
  const { out } = cli(dir, ["explain", "tags", "--", "--tags+", "x"]);
  assert.deepEqual(out.split("\n"), [
    "tags = web, eu, x",
    '  > defaults       ["web"]',
    '  > app.json       + ["eu"]',
    '  > flags --tags+  + ["x"]',
    "  variable: APP_TAGS",
  ]);
});

test("check reports problems, and unknown settings when strict", (t) => {
  const { dir } = workspace(t, { "app.json": { sever: { port: 1 } } });
  const relaxed = cli(dir, ["check"]);
  assert.equal(relaxed.code, 0);
  assert.match(relaxed.err, /warning: sever\.port: unknown setting, did you mean server\.port\? \(app\.json\)/);
  assert.equal(cli(dir, ["check", "--strict"]).code, 1);
  const wrong = cli(dir, ["check"], { APP_SERVER__PORT: "x", APP_LOG__COLOR: "maybe" });
  assert.equal(wrong.code, 1);
  assert.equal(wrong.err.split("\n").length, 2);
});

test("wrong command lines exit with 2", (t) => {
  const { dir } = workspace(t);
  for (const argv of [[], ["bogus"], ["show", "--bogus"], ["check", "--json"], ["get"], ["save", "x"]]) {
    assert.equal(cli(dir, argv).code, 2, argv.join(" "));
  }
});

test("diff is quiet right after save", (t) => {
  const { dir } = workspace(t, { "app.json": { "db.password": "pw" } });
  assert.equal(cli(dir, ["diff"]).code, 2);
  assert.equal(cli(dir, ["save"]).code, 0);
  assert.deepEqual(cli(dir, ["diff"]), { code: 0, out: "", err: "" });
  assert.doesNotMatch(fs.readFileSync(path.join(dir, ".tiercfg-snapshot.json"), "utf8"), /"pw"/);
});

test("diff lists values, secrets and sources", (t) => {
  const { dir, write } = workspace(t, {
    "app.json": { "db.password": "pw", "server.host": "h", "db.url": "u" },
  });
  cli(dir, ["save"]);
  write("app.json", { "db.password": "other", "server.port": 9, "log.dir": "l" });
  const { code, out } = cli(dir, ["diff"], { APP_SERVER__HOST: "h" });
  assert.equal(code, 1);
  assert.deepEqual(out.split("\n"), [
    "~ db.password: changed (secret)",
    "- db.url",
    "+ log.dir",
    "~ server.host: same value, from environment APP_SERVER__HOST instead of app.json",
    "~ server.port: 3000 -> 9",
  ]);
});

test("save --only accepts one group and keeps the rest", (t) => {
  const { dir, write } = workspace(t, { "app.json": { "server.port": 1, "log.level": "info" } });
  cli(dir, ["save"]);
  write("app.json", { "server.port": 2, "log.level": "error" });
  assert.match(cli(dir, ["save", "--only", "server"]).out, /^saved 3 settings/);
  assert.equal(cli(dir, ["diff"]).out, "~ log.level: info -> error");
});

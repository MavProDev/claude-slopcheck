"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { workspace, loadIn } = require("./helpers");

test("each layer beats the one below", (t) => {
  const { dir } = workspace(t, { "app.json": { server: { port: 1000, host: "file" } } });
  const env = { APP_SERVER__PORT: "2000" };
  assert.equal(loadIn(dir).get("server.port"), 1000);
  assert.equal(loadIn(dir, { env }).get("server.port"), 2000);
  const config = loadIn(dir, { env, argv: ["--server.port", "4000"] });
  assert.equal(config.get("server.port"), 4000);
  assert.equal(config.get("server.host"), "file");
  assert.equal(config.get("log.level"), "info");
});

test("local files beat shared ones and ini beats json", (t) => {
  const { dir } = workspace(t, {
    "app.json": { "server.host": "a", "server.port": 1, "log.level": "error" },
    "app.ini": "# comment\n[server]\nhost = b\nport = 2\n",
    "app.local.json": '{ /* mine */ "server": { "host": "c//d" } } // end',
  });
  const config = loadIn(dir);
  assert.equal(config.get("server.host"), "c//d");
  assert.equal(config.get("server.port"), 2);
  assert.equal(config.get("log.level"), "error");
});

test("ini keeps equals signs and removes quotes", (t) => {
  const { dir } = workspace(t, { "app.ini": '[db]\nurl = "pg://x?a=1#b"\n' });
  assert.equal(loadIn(dir).get("db.url"), "pg://x?a=1#b");
});

test("extends reads the parents first and shared parents once", (t) => {
  const { dir } = workspace(t, {
    "app.json": { extends: ["conf/a.json", "conf/b.json"], "log.level": "debug" },
    "conf/a.json": { extends: "base.json", "server.host": "a" },
    "conf/b.json": { extends: "base.json", "server.port": 7 },
    "conf/base.json": { "server.host": "base", "server.port": 1, "log.level": "error" },
  });
  const config = loadIn(dir);
  assert.equal(config.get("server.host"), "a");
  assert.equal(config.get("server.port"), 7);
  assert.equal(config.get("log.level"), "debug");
});

test("files that extend each other are refused", (t) => {
  const { dir } = workspace(t, {
    "app.json": { extends: "other.json" },
    "other.json": { extends: "app.json" },
  });
  assert.throws(() => loadIn(dir), /extend each other: app\.json -> other\.json -> app\.json/);
});

test("lists are replaced, or extended with +", (t) => {
  const { dir } = workspace(t, { "app.json": { "tags+": ["eu"] } });
  assert.deepEqual(loadIn(dir).get("tags"), ["web", "eu"]);
  assert.deepEqual(loadIn(dir, { argv: ["--tags+", "x,y"] }).get("tags"), ["web", "eu", "x", "y"]);
  assert.deepEqual(loadIn(dir, { env: { APP_TAGS: "a, b" } }).get("tags"), ["a", "b"]);
  assert.deepEqual(loadIn(dir, { argv: ["--tags", "a", "--tags=b"] }).get("tags"), ["a", "b"]);
});

test("null brings back the default, also for a group", (t) => {
  const { dir } = workspace(t, {
    "app.json": { server: { host: "x", port: 9 }, "db.url": "u" },
    "app.local.json": { server: null, "db.url": null },
  });
  const config = loadIn(dir);
  assert.equal(config.get("server.host"), "localhost");
  assert.equal(config.get("server.port"), 3000);
  assert.equal(config.get("db.url"), undefined);
  assert.equal(config.explain("server.port").source, "defaults");
});

test("flags understand booleans and report mistakes", (t) => {
  const { dir } = workspace(t);
  assert.equal(loadIn(dir, { argv: ["--no-log.color"] }).get("log.color"), false);
  assert.equal(loadIn(dir, { argv: ["--log.color=off", "--log.color"] }).get("log.color"), true);
  assert.throws(() => loadIn(dir, { argv: ["--server.prt", "1"] }), /did you mean --server\.port/);
  assert.throws(() => loadIn(dir, { argv: ["--server.port"] }), /needs a value/);
});

test("variable names split words and levels", (t) => {
  const { dir } = workspace(t);
  assert.equal(loadIn(dir, { env: { APP_SERVER__MAX_BODY: "12" } }).get("server.maxBody"), 12);
});

test("reload reads the files again", (t) => {
  const { dir, write } = workspace(t, { "app.json": { "server.port": 1 } });
  const before = loadIn(dir);
  write("app.json", { "server.port": 2 });
  const after = before.reload();
  assert.equal(after.get("server.port"), 2);
  assert.equal(before.get("server.port"), 1);
});

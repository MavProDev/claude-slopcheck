"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");
const { load } = require("../src");
const { workspace, loadIn } = require("./helpers");

test("text is turned into the type of the setting", (t) => {
  const { dir } = workspace(t);
  const env = { APP_SERVER__PORT: "81", APP_LOG__COLOR: "No", APP_PORTS: "1,2" };
  const config = loadIn(dir, { env });
  assert.equal(config.get("server.port"), 81);
  assert.equal(config.get("log.color"), false);
  assert.deepEqual(config.get("ports"), [1, 2]);
});

test("invalid values are listed together", (t) => {
  const { dir } = workspace(t, { "app.json": { server: { port: 70000 }, "log.level": "loud" } });
  assert.throws(
    () => loadIn(dir, { env: { APP_SERVER__MAX_BODY: "big" } }),
    (error) => {
      assert.deepEqual(error.problems.map((p) => p.path), ["server.port", "server.maxBody", "log.level"]);
      assert.match(error.message, /maxBody: expected a number, got "big" \(environment APP_SERVER__MAX_BODY\)/);
      return true;
    },
  );
});

test("required settings must be set", (t) => {
  const { dir } = workspace(t);
  const schema = { name: "app", settings: { key: { type: "string", required: true } } };
  assert.throws(() => load({ schema, cwd: dir, env: {} }), /key: is required but not set/);
  assert.equal(load({ schema, cwd: dir, env: { APP_KEY: "" } }).get("key"), "");
});

test("paths start from the file that contains them", (t) => {
  const { dir } = workspace(t, {
    "app.json": { extends: "shared/base.json", "log.file": "app.log" },
    "shared/base.json": { "log.dir": "../logs", "log.file": "base.log" },
  });
  const config = loadIn(dir);
  assert.equal(config.get("log.dir"), path.join(dir, "logs"));
  assert.equal(config.get("log.file"), path.join(dir, "app.log"));
});

test("references see the merged values", (t) => {
  const { dir } = workspace(t, {
    "app.json": {
      "log.dir": "logs",
      "log.file": "${log.dir}/app.log",
      "db.url": "pg://${server.host}:${ server.port }/$${x}",
      "tags": ["${server.host}", "b"],
    },
  });
  const config = loadIn(dir, { argv: ["--server.host", "h"] });
  assert.equal(config.get("log.file"), path.join(dir, "logs", "app.log"));
  assert.equal(config.get("db.url"), "pg://h:3000/${x}");
  assert.deepEqual(config.get("tags"), ["h", "b"]);
});

test("a reference needs a value to refer to", (t) => {
  const { dir } = workspace(t, { "app.json": { "db.url": "${db.replica}" } });
  assert.throws(() => loadIn(dir), /db\.url: refers to db\.replica, which is not set/);
});

test("circular references are reported", (t) => {
  const { dir } = workspace(t, {
    "app.json": { "db.url": "${db.replica}", "db.replica": "${db.url}" },
  });
  assert.throws(() => loadIn(dir), /circular reference: db\.url -> db\.replica -> db\.url/);
});

test("secrets stay masked through references", (t) => {
  const { dir } = workspace(t, {
    "app.json": { db: { password: "pw", url: "x:${db.password}", replica: "${db.url}?r" } },
  });
  const config = loadIn(dir);
  assert.equal(config.get("db.replica"), "x:pw?r");
  assert.deepEqual(config.toObject({ mask: true }).db, {
    password: "******", url: "******", replica: "******",
  });
});

test("schema mistakes are reported", () => {
  const compile = (settings) => load({ schema: { name: "app", settings }, env: {}, files: [] });
  assert.throws(() => compile({ a: { type: "int" } }), /a: type must be one of/);
  assert.throws(() => compile({ a: { type: "string", secrte: true } }), /unknown option "secrte"/);
  assert.throws(() => compile({ a: { type: "string" }, "a.b": { type: "string" } }), /both a setting and a group/);
  assert.throws(() => compile({ aB: { type: "string" }, a_b: { type: "string" } }), /both read APP_A_B/);
});

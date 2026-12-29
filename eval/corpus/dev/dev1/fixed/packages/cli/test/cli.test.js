import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { test } from "node:test";

const MAIN = fileURLToPath(new URL("../src/main.js", import.meta.url));
const run = (...args) => spawnSync(process.execPath, [MAIN, ...args], { encoding: "utf8" });

test("prints the fee", () => {
  assert.equal(run("fee", "1000", "500").stdout, "100\n");
});

test("bad input prints a message", () => {
  assert.match(run("fee", "abc", "500").stderr, /whole cents/);
});

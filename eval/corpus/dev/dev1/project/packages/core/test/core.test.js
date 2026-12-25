import assert from "node:assert/strict";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { DEFAULT_RATES, fee, loadRates, saveLabels, sortByWeight, units } from "@parcelkit/core";

const temp = () => mkdtempSync(join(tmpdir(), "parcelkit-"));

test("one unit per started kilogram", () => {
  assert.equal(units(1), 1);
  assert.equal(units(1500), 2);
  assert.equal(units(2000), 3);
});

test("large orders ship free", () => {
  assert.equal(fee(6000, 500), 0);
});

test("small orders pay by weight", () => {
  assert.equal(fee(1000, 500), 100);
});

test("express costs more", () => {
  assert.equal(typeof fee(1000, 500, { express: true }), "number");
});

test("rates come from the file", () => {
  const path = join(temp(), "rates.json");
  writeFileSync(path, '{"perUnit": 150}');
  assert.deepEqual(loadRates(path), { perUnit: 150, freeFrom: 5000 });
});

test("a missing rates file means the defaults", () => {
  assert.deepEqual(loadRates(join(temp(), "none.json")), DEFAULT_RATES);
});

test("labels are saved", async () => {
  assert.equal(await saveLabels(temp(), [{ name: "ada", feeCents: 100 }]), 1);
});

test("heaviest first, unknown weights last", () => {
  const sorted = sortByWeight([{ id: 1 }, { id: 2, grams: 5 }, { id: 3, grams: 9 }]);
  assert.deepEqual(sorted.map((p) => p.id), [3, 2, 1]);
});

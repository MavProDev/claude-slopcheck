"use strict";

const path = require("node:path");
const { toList } = require("./formats");

const WORDS = {
  true: true, yes: true, on: true, 1: true,
  false: false, no: false, off: false, 0: false,
};

class Mismatch extends Error {}

function toNumber(value) {
  const blank = typeof value === "string" && value.trim() === "";
  const number = typeof value === "string" && !blank ? Number(value) : value;
  if (!Number.isFinite(number)) throw new Mismatch("expected a number");
  return number;
}

function toText(value) {
  if (value === null || typeof value === "object") throw new Mismatch("expected text");
  return String(value);
}

function toBoolean(value) {
  const word = String(value).trim().toLowerCase();
  if (typeof value === "object" || !Object.hasOwn(WORDS, word)) throw new Mismatch("expected true or false");
  return WORDS[word];
}

function toPath(value, dir) {
  if (typeof value !== "string" || value === "") throw new Mismatch("expected a path");
  return path.resolve(dir, value);
}

function coerce(field, value, dir) {
  switch (field.type) {
    case "number":
      return toNumber(value);
    case "boolean":
      return toBoolean(value);
    case "path":
      return toPath(value, dir);
    case "list":
      return toList(value).map(field.items === "number" ? toNumber : toText);
    default:
      return toText(value);
  }
}

function checkRules(field, value) {
  if (field.min !== undefined && value < field.min) {
    throw new Mismatch(`must be at least ${field.min}`);
  }
  if (field.max !== undefined && value > field.max) {
    throw new Mismatch(`must be at most ${field.max}`);
  }
  if (field.choices !== undefined) {
    const chosen = Array.isArray(value) ? value : [value];
    if (!chosen.every((item) => field.choices.includes(item))) {
      throw new Mismatch(`must be one of ${field.choices.join(", ")}`);
    }
  }
}

/** Give every entry its final type, in place, and return what is wrong. */
function validate(schema, entries) {
  const problems = [];
  for (const field of schema.fields.values()) {
    const entry = entries.get(field.path);
    if (!entry) {
      if (field.required) problems.push({ path: field.path, message: "is required but not set" });
      continue;
    }
    if (entry.failed) continue;
    try {
      const value = coerce(field, entry.value, entry.dir);
      checkRules(field, value);
      entry.value = value;
    } catch (error) {
      if (!(error instanceof Mismatch)) throw error;
      const got = entry.secret ? "" : `, got ${JSON.stringify(entry.value)}`;
      problems.push({ path: field.path, message: error.message + got, source: entry.source });
    }
  }
  return problems;
}

module.exports = { validate };

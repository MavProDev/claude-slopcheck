"use strict";

const path = require("node:path");
const { ConfigError } = require("./errors");
const { parseJson } = require("./formats");
const { readText } = require("./files");
const { variableName } = require("./env");

const TYPES = ["string", "number", "boolean", "path", "list"];
const OPTIONS = [
  "type", "default", "required", "secret", "choices",
  "min", "max", "items", "env", "description",
];
const NAME = /^[A-Za-z][\w-]*(\.[A-Za-z][\w-]*)*$/;

function distance(a, b) {
  let row = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const next = [i];
    for (let j = 1; j <= b.length; j++) {
      const swap = row[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1);
      next.push(Math.min(swap, row[j] + 1, next[j - 1] + 1));
    }
    row = next;
  }
  return row[b.length];
}

class Schema {
  constructor(name, fields) {
    this.name = name;
    this.fields = fields;
  }

  /** Paths of the setting with this name, or of all settings in this group. */
  under(prefix) {
    return [...this.fields.keys()].filter(
      (name) => name === prefix || name.startsWith(`${prefix}.`),
    );
  }

  /** The closest known name, if it is close enough to be a typo. */
  suggest(name) {
    let best = null;
    let score = 3;
    for (const known of this.fields.keys()) {
      const d = distance(name.toLowerCase(), known.toLowerCase());
      if (d < score) {
        best = known;
        score = d;
      }
    }
    return best;
  }

  defaultsLayer(cwd) {
    const settings = [];
    for (const field of this.fields.values()) {
      if (field.default !== undefined) {
        settings.push({ path: field.path, value: field.default, append: false });
      }
    }
    return { name: "defaults", dir: cwd, settings };
  }
}

function compileField(name, spec, prefix) {
  const fail = (message) => {
    throw new ConfigError(`schema: ${name}: ${message}`);
  };
  if (!NAME.test(name)) fail("not a valid setting name");
  if (spec === null || typeof spec !== "object") fail("expected an object");
  for (const option of Object.keys(spec)) {
    if (!OPTIONS.includes(option)) fail(`unknown option "${option}"`);
  }
  if (!TYPES.includes(spec.type)) fail(`type must be one of ${TYPES.join(", ")}`);
  if (spec.default === null) fail("a default cannot be null, leave it out instead");
  if (spec.items !== undefined && spec.type !== "list") fail("only a list has items");
  if (spec.items !== undefined && !["string", "number"].includes(spec.items)) {
    fail("items must be string or number");
  }
  if (spec.choices !== undefined && !Array.isArray(spec.choices)) fail("choices must be a list");
  if ((spec.min !== undefined || spec.max !== undefined) && spec.type !== "number") {
    fail("only a number has min and max");
  }
  return { ...spec, path: name, env: spec.env || variableName(name, prefix) };
}

function compileSchema(data) {
  if (data instanceof Schema) return data;
  if (typeof data.name !== "string" || !/^[\w-]+$/.test(data.name)) {
    throw new ConfigError('schema: "name" must be a plain word');
  }
  const prefix =
    data.envPrefix === undefined
      ? `${data.name.replace(/-/g, "_").toUpperCase()}_`
      : data.envPrefix;
  const fields = new Map();
  const variables = new Map();
  for (const [name, spec] of Object.entries(data.settings || {})) {
    const field = compileField(name, spec, prefix);
    if (variables.has(field.env)) {
      throw new ConfigError(
        `schema: ${name} and ${variables.get(field.env)} both read ${field.env}`,
      );
    }
    variables.set(field.env, name);
    fields.set(name, field);
  }
  const schema = new Schema(data.name, fields);
  for (const name of fields.keys()) {
    if (schema.under(name).length > 1) {
      throw new ConfigError(`schema: ${name} is both a setting and a group`);
    }
  }
  return schema;
}

/** Accepts a file name, plain data or a compiled schema. */
function readSchema(source, cwd) {
  if (typeof source !== "string") return compileSchema(source);
  return compileSchema(parseJson(readText(path.resolve(cwd, source), source), source));
}

module.exports = { Schema, compileSchema, readSchema };

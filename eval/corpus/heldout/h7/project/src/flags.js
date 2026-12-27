"use strict";

const { UsageError } = require("./errors");
const { toList } = require("./formats");

/** Which setting does a flag name mean, and how? */
function lookUp(name, schema) {
  if (schema.fields.has(name)) {
    return { field: schema.fields.get(name), append: false, negated: false };
  }
  if (name.endsWith("+")) {
    const field = schema.fields.get(name.slice(0, -1));
    if (field) return { field, append: true, negated: false };
  }
  if (name.startsWith("no-")) {
    const field = schema.fields.get(name.slice(3));
    if (field && field.type === "boolean") return { field, append: false, negated: true };
  }
  const hint = schema.suggest(name);
  throw new UsageError(`unknown setting --${name}${hint ? `, did you mean --${hint}?` : ""}`);
}

function flagLayer(schema, argv, cwd) {
  const settings = [];
  const lists = new Map();
  const queue = [...argv];

  while (queue.length > 0) {
    const word = queue.shift();
    if (!/^--[^-]/.test(word)) throw new UsageError(`expected --setting, got ${word}`);
    const equals = word.indexOf("=");
    const name = equals < 0 ? word.slice(2) : word.slice(2, equals);
    const { field, append, negated } = lookUp(name, schema);

    let value;
    if (negated) {
      if (equals >= 0) throw new UsageError(`--${name} takes no value`);
      value = false;
    } else if (equals >= 0) {
      value = word.slice(equals + 1);
    } else if (field.type === "boolean") {
      value = true;
    } else if (queue.length === 0 || queue[0].startsWith("--")) {
      throw new UsageError(`--${name} needs a value`);
    } else {
      value = queue.shift();
    }

    if (field.type === "list" && lists.has(name)) {
      lists.get(name).value.push(...toList(value));
      continue;
    }
    const setting = { path: field.path, value, append, from: `--${name}` };
    if (field.type === "list") {
      setting.value = toList(value);
      lists.set(name, setting);
    }
    settings.push(setting);
  }
  return { name: "flags", dir: cwd, settings };
}

module.exports = { flagLayer };

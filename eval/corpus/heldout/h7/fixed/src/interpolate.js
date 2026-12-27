"use strict";

const { resolve: absolute } = require("node:path");

const REFERENCE = /\$?\$\{([^}]*)\}/g;

class ReferenceProblem extends Error {
  constructor(path, message) {
    super(message);
    this.path = path;
  }
}

/**
 * Replace ${other.setting} in text and in the items of lists, in place.
 * Returns the problems found, at most one per setting.
 */
function resolveReferences(entries) {
  const resolved = new Set();

  function resolve(path, trail) {
    const entry = entries.get(path);
    if (resolved.has(path)) return entry;
    if (trail.includes(path)) {
      const loop = [...trail.slice(trail.indexOf(path)), path];
      throw new ReferenceProblem(path, `circular reference: ${loop.join(" -> ")}`);
    }

    const fill = (text) => {
      if (typeof text !== "string") return text;
      return text.replace(REFERENCE, (match, inner) => {
        if (match.startsWith("$$")) return match.slice(1);
        const name = inner.trim();
        if (!entries.has(name)) {
          throw new ReferenceProblem(path, `refers to ${name}, which is not set`);
        }
        const target = resolve(name, [...trail, path]);
        if (target.field.type === "list") {
          throw new ReferenceProblem(path, `refers to ${name}, which is a list`);
        }
        if (target.secret) entry.secret = true;
        return String(target.value);
      });
    };

    entry.value = Array.isArray(entry.value) ? entry.value.map(fill) : fill(entry.value);
    if (entry.field.type === "path" && typeof entry.value === "string" && entry.value !== "") {
      entry.value = absolute(entry.dir, entry.value);
    }
    resolved.add(path);
    return entry;
  }

  const problems = new Map();
  for (const path of entries.keys()) {
    try {
      resolve(path, []);
    } catch (error) {
      if (!(error instanceof ReferenceProblem)) throw error;
      entries.get(path).failed = true;
      const { source } = entries.get(error.path);
      problems.set(error.path, { path: error.path, message: error.message, source });
    }
  }
  return [...problems.values()];
}

module.exports = { resolveReferences };

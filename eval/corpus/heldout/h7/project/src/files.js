"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { ConfigError } = require("./errors");
const { parse, flatten, toList } = require("./formats");

const SUFFIXES = [".json", ".ini", ".local.json", ".local.ini"];

/** Settings files that exist for an application, weakest first. */
function discover(name, cwd) {
  return SUFFIXES.map((suffix) => path.join(cwd, name + suffix)).filter((file) =>
    fs.existsSync(file),
  );
}

function readText(file, label) {
  try {
    return fs.readFileSync(file, "utf8").replace(/^\uFEFF/, "");
  } catch (error) {
    const reason = error.code === "ENOENT" ? "no such file" : error.message;
    throw new ConfigError(`cannot read ${label}: ${reason}`);
  }
}

/** One layer per file. The files a file extends come right before it. */
function readFileLayers(files, cwd) {
  const loaded = new Set();
  const label = (file) => path.relative(cwd, file) || file;

  function expand(file, trail) {
    if (trail.includes(file)) {
      const loop = [...trail.slice(trail.indexOf(file)), file].map(label);
      throw new ConfigError(`files extend each other: ${loop.join(" -> ")}`);
    }
    if (loaded.has(file)) return [];

    const { extends: parents, ...data } = parse(readText(file, label(file)), label(file));
    const dir = path.dirname(file);
    const layers = [];
    for (const parent of parents === undefined ? [] : toList(parents)) {
      if (typeof parent !== "string") {
        throw new ConfigError(`${label(file)}: "extends" takes a file name or a list of them`);
      }
      layers.push(...expand(path.resolve(dir, parent), [...trail, file]));
    }
    loaded.add(file);
    layers.push({ name: label(file), dir, settings: flatten(data) });
    return layers;
  }

  return files.flatMap((file) => expand(path.resolve(cwd, file), []));
}

module.exports = { discover, readFileLayers, readText };

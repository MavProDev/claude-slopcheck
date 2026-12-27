"use strict";

const path = require("node:path");
const { ConfigError } = require("./errors");

/** Blank out comments, leaving strings and line numbers untouched. */
function stripComments(text) {
  return text.replace(
    /"(?:\\.|[^"\\])*"|\/\/[^\n]*|\/\*[\s\S]*?\*\//g,
    (match) => (match[0] === '"' ? match : match.replace(/[^\n]/g, " ")),
  );
}

function parseJson(text, file) {
  let data;
  try {
    data = JSON.parse(stripComments(text));
  } catch (error) {
    throw new ConfigError(`${file}: ${error.message}`);
  }
  if (data === null || typeof data !== "object" || Array.isArray(data)) {
    throw new ConfigError(`${file}: expected an object at the top level`);
  }
  return data;
}

function unquote(text) {
  const quoted = /^"(.*)"$/.exec(text) || /^'(.*)'$/.exec(text);
  return quoted ? quoted[1] : text;
}

function parseIni(text, file) {
  const data = {};
  let section = "";
  text.split(/\r?\n/).forEach((raw, index) => {
    const line = raw.trim();
    if (line === "" || line[0] === "#" || line[0] === ";") return;
    const header = /^\[([^\]]+)\]$/.exec(line);
    if (header) {
      section = `${header[1].trim()}.`;
      return;
    }
    const equals = line.indexOf("=");
    if (equals < 1) {
      throw new ConfigError(`${file}: line ${index + 1}: expected "name = value"`);
    }
    const key = line.slice(0, equals).trim();
    data[section + key] = unquote(line.slice(equals + 1).trim());
  });
  return data;
}

function parse(text, file) {
  const extension = path.extname(file).toLowerCase();
  if (extension === ".json") return parseJson(text, file);
  if (extension === ".ini") return parseIni(text, file);
  throw new ConfigError(`${file}: unknown format, use .json or .ini`);
}

/** Turn nested data into a list of { path, value, append }. */
function flatten(data, prefix = "") {
  const settings = [];
  for (const [key, value] of Object.entries(data)) {
    const name = prefix + key;
    if (value !== null && typeof value === "object" && !Array.isArray(value)) {
      settings.push(...flatten(value, `${name}.`));
    } else if (name.endsWith("+")) {
      settings.push({ path: name.slice(0, -1), value, append: true });
    } else {
      settings.push({ path: name, value, append: false });
    }
  }
  return settings;
}

/** Lists may be written as an array or as text with commas. */
function toList(value) {
  if (Array.isArray(value)) return value;
  if (typeof value !== "string") return [value];
  return value
    .split(",")
    .map((item) => item.trim())
    .filter((item) => item !== "");
}

module.exports = { parse, parseJson, flatten, toList };

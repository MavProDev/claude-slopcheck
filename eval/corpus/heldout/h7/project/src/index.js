"use strict";

const path = require("node:path");
const { ConfigError, UsageError } = require("./errors");
const { discover, readFileLayers } = require("./files");
const { envLayer } = require("./env");
const { flagLayer } = require("./flags");
const { readSchema } = require("./schema");
const { merge } = require("./merge");
const { resolveReferences } = require("./interpolate");
const { validate } = require("./validate");
const { maskedValue, nest } = require("./render");

const DEFAULT_SCHEMA = "tiercfg.schema.json";

class Config {
  constructor(schema, entries, warnings, options) {
    this.schema = schema;
    this.entries = entries;
    this.warnings = warnings;
    this.options = options;
  }

  field(name) {
    const field = this.schema.fields.get(name);
    if (!field) {
      const hint = this.schema.suggest(name);
      throw new UsageError(`unknown setting ${name}${hint ? `, did you mean ${hint}?` : ""}`);
    }
    return field;
  }

  /** The value of a setting, or undefined when nothing sets it. */
  get(name) {
    this.field(name);
    const entry = this.entries.get(name);
    return entry ? entry.value : undefined;
  }

  /** Where a value came from: { value, source, history }, or null. */
  explain(name) {
    this.field(name);
    const entry = this.entries.get(name);
    if (!entry) return null;
    return {
      value: maskedValue(entry),
      source: entry.source,
      history: entry.history.map(({ source, live }) => ({ source, live })),
    };
  }

  toObject({ mask = false } = {}) {
    return nest(this.entries, mask ? maskedValue : (entry) => entry.value);
  }

  /** A new Config from the same schema and options, with the inputs read again. */
  reload() {
    return load({ ...this.options, schema: this.schema });
  }
}

/**
 * Read all layers, merge them and check the result.
 * Throws a ConfigError with a list of problems when the settings are not valid.
 */
function load(options = {}) {
  const { files, env = process.env, argv = [], strict = false } = options;
  const cwd = path.resolve(options.cwd || ".");
  const schema = readSchema(options.schema || DEFAULT_SCHEMA, cwd);
  const layers = [
    schema.defaultsLayer(cwd),
    ...readFileLayers(files || discover(schema.name, cwd), cwd),
    envLayer(schema, env, cwd),
    flagLayer(schema, argv, cwd),
  ];

  const { entries, problems, unknown } = merge(schema, layers);
  if (strict) problems.push(...unknown);
  problems.push(...resolveReferences(entries));
  if (problems.length > 0) throw new ConfigError(problems);

  const invalid = validate(schema, entries);
  if (invalid.length > 0) throw new ConfigError(invalid);

  return new Config(schema, entries, strict ? [] : unknown, { ...options, cwd });
}

module.exports = { load, Config, ConfigError, UsageError, DEFAULT_SCHEMA };

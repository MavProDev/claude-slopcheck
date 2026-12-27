"use strict";

const path = require("node:path");
const { load, ConfigError, UsageError, DEFAULT_SCHEMA } = require("./index");
const { formatProblem } = require("./errors");
const { maskedValue, valueText, nest, renderList, renderExplanation } = require("./render");
const { readSnapshot, saveSnapshot, compareSnapshot } = require("./snapshot");

const HELP = `usage: tiercfg <command> [options] [-- --setting value ...]

commands:
  show [prefix]       print the merged settings
  get <setting>       print one value; exit 1 when it is not set
  explain [setting]   show which layers touched a setting, or every setting
  check               validate and list every invalid setting
  save                remember the current settings in the snapshot file
  diff                compare with the snapshot; exit 1 when something differs
  help                print this text

options:
  --schema <file>     schema to use (default: ${DEFAULT_SCHEMA})
  --config <file>     settings file, can be repeated; replaces the search
  --snapshot <file>   snapshot file (default: .tiercfg-snapshot.json)
  --only <prefix>     save: update only this setting or group
  --strict            treat unknown settings in files as errors
  --json              show: print JSON
  --reveal            show, get: print secrets in the clear

Everything after -- is read as flags for the settings themselves.`;

const VALUE_OPTIONS = ["schema", "config", "snapshot", "only"];
const SWITCHES = ["strict", "json", "reveal"];
const ONLY_FOR = { only: ["save"], json: ["show"], reveal: ["show", "get"] };

function parseArguments(argv) {
  const split = argv.indexOf("--");
  const own = split < 0 ? [...argv] : argv.slice(0, split);
  const parsed = {
    words: [],
    config: [],
    schema: DEFAULT_SCHEMA,
    snapshot: ".tiercfg-snapshot.json",
    flags: split < 0 ? [] : argv.slice(split + 1),
    used: [],
  };
  while (own.length > 0) {
    const word = own.shift();
    if (!word.startsWith("--")) {
      parsed.words.push(word);
      continue;
    }
    const name = word.slice(2);
    if (SWITCHES.includes(name)) {
      parsed[name] = true;
    } else if (VALUE_OPTIONS.includes(name)) {
      if (own.length === 0) throw new UsageError(`${word} needs a value`);
      const value = own.shift();
      if (name === "config") parsed.config.push(value);
      else parsed[name] = value;
    } else {
      throw new UsageError(`unknown option ${word}`);
    }
    parsed.used.push(name);
  }
  return parsed;
}

function pathsUnder(config, prefix) {
  const names = config.schema.under(prefix);
  if (names.length === 0) config.field(prefix);
  return names;
}

const COMMANDS = {
  show(config, args, io) {
    const [prefix] = args.words;
    const names = prefix ? pathsUnder(config, prefix) : [...config.schema.fields.keys()];
    const entries = names
      .filter((name) => config.entries.has(name))
      .map((name) => [name, config.entries.get(name)]);
    if (args.json) {
      const pick = args.reveal ? (entry) => entry.value : maskedValue;
      io.out(JSON.stringify(nest(entries, pick), null, 2));
    } else if (entries.length > 0) {
      io.out(renderList(entries, args.reveal));
    }
    return 0;
  },

  get(config, args, io) {
    const [name] = args.words;
    if (!name) throw new UsageError("get needs a setting");
    config.field(name);
    const entry = config.entries.get(name);
    if (!entry) return 1;
    io.out(valueText(args.reveal ? entry.value : maskedValue(entry)));
    return 0;
  },

  explain(config, args, io) {
    const names = args.words.length > 0 ? args.words : [...config.schema.fields.keys()];
    for (const name of names) {
      io.out(renderExplanation(name, config.entries.get(name), config.field(name)));
    }
    return 0;
  },

  check(config, args, io) {
    io.out(`ok: ${config.entries.size} settings`);
    return 0;
  },

  save(config, args, io) {
    const names = args.only ? pathsUnder(config, args.only) : null;
    const count = saveSnapshot(args.snapshotFile, config.entries, names);
    io.out(`saved ${count} settings to ${args.snapshot}`);
    return 0;
  },

  diff(config, args, io) {
    const snapshot = readSnapshot(args.snapshotFile);
    if (!snapshot) throw new UsageError(`no snapshot at ${args.snapshot}, run save first`);
    const lines = compareSnapshot(snapshot, config.entries);
    for (const line of lines) io.out(line);
    return lines.length > 0 ? 1 : 0;
  },
};

const MAX_WORDS = { show: 1, get: 1, explain: 1, check: 0, save: 0, diff: 0 };

function run(argv, io) {
  const args = parseArguments(argv);
  const command = args.words.shift();
  if (command === "help") {
    io.out(HELP);
    return 0;
  }
  if (!command) throw new UsageError("no command given, try tiercfg help");
  if (!Object.hasOwn(COMMANDS, command)) throw new UsageError(`unknown command ${command}`);
  if (args.words.length > MAX_WORDS[command]) {
    throw new UsageError(`too many arguments for ${command}`);
  }
  for (const name of args.used) {
    if (ONLY_FOR[name] && !ONLY_FOR[name].includes(command)) {
      throw new UsageError(`--${name} does not work with ${command}`);
    }
  }
  args.snapshotFile = path.resolve(io.cwd, args.snapshot);

  const config = load({
    schema: args.schema,
    files: args.config.length > 0 ? args.config : undefined,
    cwd: io.cwd,
    env: io.env,
    argv: args.flags,
    strict: args.strict,
  });
  for (const warning of config.warnings) io.err(`warning: ${formatProblem(warning)}`);
  return COMMANDS[command](config, args, io);
}

/** Run one command line; returns the exit code. */
function main(argv, io) {
  try {
    return run(argv, io);
  } catch (error) {
    if (error instanceof UsageError) {
      io.err(`tiercfg: ${error.message}`);
      return 2;
    }
    if (error instanceof ConfigError) {
      io.err(error.message);
      return 1;
    }
    throw error;
  }
}

module.exports = { main, HELP };

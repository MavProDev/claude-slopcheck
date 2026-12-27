'use strict';

const { UsageError } = require('./errors');

/** Split arguments into positional ones and --name values. "--" ends the options. */
function parseArgs(args) {
  const words = [];
  const options = Object.create(null);
  for (let i = 0; i < args.length; i += 1) {
    const arg = args[i];
    if (arg === '--') {
      words.push(...args.slice(i + 1));
      break;
    }
    if (!arg.startsWith('--')) {
      words.push(arg);
      continue;
    }
    const [, name, inline] = /^--([^=]*)(?:=(.*))?$/s.exec(arg);
    if (Object.hasOwn(options, name)) throw new UsageError(`--${name} is given twice`);
    if (inline === undefined) i += 1;
    const value = inline ?? args[i];
    if (inline === undefined && (value ?? '--').startsWith('--')) {
      throw new UsageError(`--${name} needs a value`);
    }
    options[name] = value;
  }
  return { words, options };
}

/** Check what a command was given against what it takes. */
function checkArgs(command, { words, options }, spec) {
  const unknown = Object.keys(options).find((name) => name !== 'file' && !spec.options.includes(name));
  if (unknown !== undefined) throw new UsageError(`"${command}" has no option --${unknown}`);
  const [least, most] = spec.words;
  if (words.length < least) throw new UsageError(`"${command}" needs more arguments`);
  if (words.length > most) throw new UsageError(`"${command}" got too many arguments`);
}

function numberOption(options, name, fallback) {
  if (!Object.hasOwn(options, name)) return fallback;
  if (!/^\d{1,6}$/.test(options[name]) || Number(options[name]) === 0) {
    throw new UsageError(`--${name} must be a whole number above 0`);
  }
  return Number(options[name]);
}

module.exports = { checkArgs, numberOption, parseArgs };

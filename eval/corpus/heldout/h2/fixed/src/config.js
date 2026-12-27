import path from 'node:path';
import { UserError, readJson } from './util.js';

export const CONFIG_FILE = 'quire.json';

const DEFAULTS = {
  title: 'Notes',
  base: '/',
  out: '_site',
  language: 'en',
  order: 'date',
  contents: 3,
  ignore: [],
};

const isText = (value) => typeof value === 'string' && value.trim() !== '';

const RULES = {
  title: { ok: isText, expected: 'a text' },
  base: {
    ok: (value) => isText(value) && /^\/(?!\/)\S*$/.test(value),
    expected: 'a path that starts with "/"',
  },
  out: { ok: isText, expected: 'a folder' },
  language: {
    ok: (value) => isText(value) && /^[A-Za-z]+(-[A-Za-z0-9]+)*$/.test(value),
    expected: 'a language code such as "en" or "pt-BR"',
  },
  order: {
    ok: (value) => value === 'date' || value === 'title',
    expected: '"date" or "title"',
  },
  contents: {
    ok: (value) => Number.isInteger(value) && value >= 0,
    expected: 'a whole number, 0 or more',
  },
  ignore: {
    ok: (value) => Array.isArray(value) && value.every(isText),
    expected: 'a list of patterns',
  },
};

/** Checks the settings a user gave and fills in the rest. */
export function completeConfig(given, source = CONFIG_FILE) {
  if (given === null || typeof given !== 'object' || Array.isArray(given)) {
    throw new UserError(`${source}: expected an object with settings`);
  }
  for (const key of Object.keys(given)) {
    if (!Object.hasOwn(RULES, key)) throw new UserError(`${source}: unknown setting "${key}"`);
  }
  for (const [key, rule] of Object.entries(RULES)) {
    if (key in given && !rule.ok(given[key])) {
      throw new UserError(`${source}: "${key}" must be ${rule.expected}`);
    }
  }
  const config = { ...DEFAULTS, ...given };
  if (!config.base.endsWith('/')) config.base += '/';
  return config;
}

export function loadConfig(folder) {
  const file = path.join(folder, CONFIG_FILE);
  return completeConfig(readJson(file, {}), file);
}

/**
 * Where the site goes. A folder on the command line is relative to the
 * current folder, one in the settings is relative to the notes.
 */
export function outputFolder(folder, config, fromCommandLine) {
  const root = path.resolve(folder);
  const out = fromCommandLine ? path.resolve(fromCommandLine) : path.resolve(root, config.out);
  const fromOut = path.relative(out, root);
  const outside = fromOut === '..' || fromOut.startsWith(`..${path.sep}`) || path.isAbsolute(fromOut);
  if (!outside) {
    throw new UserError(`the output folder ${out} must not be or contain the notes folder`);
  }
  return out;
}

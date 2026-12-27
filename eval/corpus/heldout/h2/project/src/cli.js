import path from 'node:path';
import { parseArgs } from 'node:util';
import { VERSION, buildSite, loadSite } from './build.js';
import { loadConfig, outputFolder } from './config.js';
import { helpText } from './help.js';
import { createNote } from './notes.js';
import { cleanOutputs } from './output.js';
import { UserError, pageUrl } from './util.js';

const OK = 0;
const BROKEN_LINKS = 1;
const FAILED = 2;

const flag = { type: 'boolean', default: false };
const text = { type: 'string' };

const count = (number, noun) => `${number} ${noun}${number === 1 ? '' : 's'}`;
const describe = ({ note, name }) => `${note.path}: no note called "${name}"`;

function build([folder = '.'], options, io) {
  const result = buildSite(folder, options);
  for (const link of result.broken) io.err(`warning: ${describe(link)}`);
  if (!options.quiet) {
    io.out(`${count(result.notes, 'note')}, ${count(result.redirects, 'redirect')}: `
      + `${count(result.written, 'file')} written, ${result.removed} removed in ${result.out}`);
  }
  return OK;
}

function check([folder = '.'], options, io) {
  const { broken } = loadSite(folder, options).graph;
  for (const link of broken) io.out(describe(link));
  io.out(broken.length === 0 ? 'All links lead to a note.' : count(broken.length, 'broken link'));
  return broken.length === 0 ? OK : BROKEN_LINKS;
}

function list([folder = '.'], options, io) {
  const { config, notes } = loadSite(folder, options);
  const rows = notes.map((note) => [pageUrl(config.base, note.address), note.title]);
  const width = Math.max(0, ...rows.map(([url]) => url.length));
  for (const [url, title] of rows) io.out(`${url.padEnd(width)}  ${title}`);
  return OK;
}

function create([title, folder = '.'], options, io) {
  if (title === undefined) throw new UserError('a new note needs a title');
  io.out(createNote(folder, title, { within: options.in, draft: options.draft }));
  return OK;
}

function clean([folder = '.'], options, io) {
  const out = outputFolder(folder, loadConfig(folder), options.out);
  io.out(`${count(cleanOutputs(out), 'file')} removed from ${path.relative('.', out) || '.'}`);
  return OK;
}

const COMMANDS = {
  build: { run: build, places: 1, options: { out: text, drafts: flag, force: flag, quiet: flag } },
  check: { run: check, places: 1, options: { drafts: flag } },
  list: { run: list, places: 1, options: { drafts: flag } },
  new: { run: create, places: 2, options: { in: text, draft: flag } },
  clean: { run: clean, places: 1, options: { out: text } },
};

function parse(name, args) {
  const command = COMMANDS[name];
  let parsed;
  try {
    parsed = parseArgs({
      args,
      allowPositionals: true,
      options: { ...command.options, help: { ...flag, short: 'h' } },
    });
  } catch (error) {
    throw new UserError(error.message);
  }
  if (parsed.positionals.length > command.places) {
    throw new UserError(`unexpected argument "${parsed.positionals[command.places]}"`);
  }
  if (parsed.values.out === '') throw new UserError('--out needs a folder');
  return parsed;
}

function showHelp(command, io) {
  const help = helpText(command);
  if (help === undefined) throw new UserError(`unknown command "${command}"`);
  io.out(help);
  return OK;
}

function dispatch(args, io) {
  const [name, ...rest] = args;
  if (name === undefined) {
    io.err(helpText());
    return FAILED;
  }
  if (name === '--version' || name === '-v') {
    io.out(VERSION);
    return OK;
  }
  if (name === '--help' || name === '-h' || name === 'help') return showHelp(rest[0], io);
  if (!Object.hasOwn(COMMANDS, name)) {
    throw new UserError(`unknown command "${name}"; try "quire help"`);
  }
  const { values, positionals } = parse(name, rest);
  return values.help ? showHelp(name, io) : COMMANDS[name].run(positionals, values, io);
}

/** Runs one command and returns the exit code. */
export function main(args, io) {
  try {
    return dispatch(args, io);
  } catch (error) {
    io.err(error instanceof UserError ? `quire: ${error.message}` : error.stack);
    return FAILED;
  }
}

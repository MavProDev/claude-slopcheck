import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { CONFIG_FILE } from './config.js';
import { parseFrontMatter, parseList } from './frontmatter.js';
import { MANIFEST_FILE } from './output.js';
import { UserError, slugify, slugifyPath, uniqueNames } from './util.js';

const NOTE = /\.md$/i;

/** Turns an ignore pattern into a test on a path. "*" stops at a slash. */
function matcher(pattern) {
  const source = pattern
    .split('*')
    .map((part) => part.replace(/[.+?^${}()|[\]\\]/g, '\\$&'))
    .join('[^/]*');
  const expression = new RegExp(`^${source}$`);
  return pattern.includes('/')
    ? (file) => expression.test(file)
    : (file) => expression.test(path.posix.basename(file));
}

/** All files of a notes folder as paths with forward slashes, in path order. */
export function scanFolder(folder, { ignore = [], out } = {}) {
  if (!fs.statSync(folder, { throwIfNoEntry: false })?.isDirectory()) {
    throw new UserError(`${folder}: no such folder`);
  }
  const ignored = ignore.map(matcher);
  const found = [];

  const walk = (relative) => {
    for (const entry of fs.readdirSync(path.join(folder, relative), { withFileTypes: true })) {
      const file = path.posix.join(relative, entry.name);
      if (/^[._]/.test(entry.name) || ignored.some((matches) => matches(file))) continue;
      if (entry.isFile() && file !== CONFIG_FILE) found.push(file);
      if (entry.isDirectory()) {
        const full = path.resolve(folder, file);
        if (full !== out && !fs.existsSync(path.join(full, MANIFEST_FILE))) walk(file);
      }
    }
  };
  walk('');

  found.sort((a, b) => (a < b ? -1 : 1));
  return {
    notes: found.filter((file) => NOTE.test(file)),
    assets: found.filter((file) => !NOTE.test(file)),
  };
}

/** A first line like "# Tomatoes" is the title when no field gives one. */
function takeTitle(fields, body, file) {
  if (fields.title) return { title: fields.title, body };
  const heading = /^\s*?# +(\S.*?)[ \t]*(?:\n|$)/.exec(body);
  if (heading) return { title: heading[1], body: body.slice(heading[0].length) };
  return { title: path.posix.basename(file).replace(NOTE, ''), body };
}

export function parseNote(file, text) {
  const source = text.replace(/^\ufeff/, '').replace(/\r\n?/g, '\n');
  const { fields, body } = parseFrontMatter(source, file);
  const tags = parseList(fields.tags).map((tag) => tag.toLowerCase().replace(/\s+/g, '-'));
  return {
    path: file,
    source,
    ...takeTitle(fields, body, file),
    id: fields.id || null,
    date: fields.date || null,
    summary: fields.summary || '',
    tags: [...new Set(tags)],
    aliases: parseList(fields.aliases).map(slugifyPath).filter(Boolean),
    draft: fields.draft?.toLowerCase() === 'true',
  };
}

/** Reads the notes that belong on the site and gives each its address. */
export function readNotes(folder, files, { drafts = false } = {}) {
  const notes = files
    .map((file) => parseNote(file, fs.readFileSync(path.join(folder, file), 'utf8')))
    .filter((note) => drafts || !note.draft);

  const unique = uniqueNames();
  const owners = new Map();
  for (const note of notes) {
    note.address = unique(slugifyPath(note.path.replace(NOTE, '')));
    if (!note.id) continue;
    if (owners.has(note.id)) {
      throw new UserError(`${note.path}: id "${note.id}" is already used by ${owners.get(note.id)}`);
    }
    owners.set(note.id, note.path);
  }
  return notes;
}

function today() {
  const now = new Date();
  const two = (number) => String(number).padStart(2, '0');
  return `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;
}

/** Starts a note and returns its path. Never replaces a file. */
export function createNote(folder, title, { within = '', draft = false } = {}) {
  const clean = title.replace(/\s+/g, ' ').trim();
  if (clean === '') throw new UserError('a new note needs a title');
  const parts = path.normalize(within).split(path.sep).filter((part) => part !== '' && part !== '.');
  if (path.isAbsolute(within) || parts.some((part) => /^[._]/.test(part))) {
    throw new UserError(`${within}: not a folder that quire reads notes from`);
  }
  if (!fs.existsSync(folder)) throw new UserError(`${folder}: no such folder`);

  const file = path.join(folder, ...parts, `${slugify(clean) || 'note'}.md`);
  const fields = [`title: "${clean}"`, `id: ${crypto.randomUUID()}`, `date: ${today()}`];
  if (draft) fields.push('draft: true');
  fs.mkdirSync(path.dirname(file), { recursive: true });
  try {
    fs.writeFileSync(file, `---\n${fields.join('\n')}\n---\n\n`, { flag: 'wx' });
  } catch (error) {
    if (error.code === 'EEXIST') throw new UserError(`${file} already exists`);
    throw error;
  }
  return file;
}

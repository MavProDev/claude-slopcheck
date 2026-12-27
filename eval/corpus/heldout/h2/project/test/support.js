import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { after } from 'node:test';
import { main } from '../src/cli.js';

const made = [];
after(() => made.forEach((folder) => fs.rmSync(folder, { recursive: true, force: true })));

/** A temporary notes folder with the given files. */
export function notesFolder(files) {
  const folder = fs.mkdtempSync(path.join(os.tmpdir(), 'quire-'));
  made.push(folder);
  for (const [file, text] of Object.entries(files)) write(folder, file, text);
  return folder;
}

export function write(folder, file, text) {
  const target = path.join(folder, file);
  fs.mkdirSync(path.dirname(target), { recursive: true });
  fs.writeFileSync(target, text);
}

export const read = (folder, file) => fs.readFileSync(path.join(folder, file), 'utf8');
export const exists = (folder, file) => fs.existsSync(path.join(folder, file));

export function quire(...args) {
  const out = [];
  const err = [];
  const code = main(args, { out: (text) => out.push(text), err: (text) => err.push(text) });
  return { code, out: out.join('\n'), err: err.join('\n') };
}

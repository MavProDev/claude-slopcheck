import fs from 'node:fs';
import path from 'node:path';
import { UserError, readJson } from './util.js';

const STATE_FILE = path.join('.quire', 'addresses.json');

/**
 * The address book of a notes folder: where each note with an id is now,
 * and the addresses that such notes had before.
 */
export function loadHistory(folder) {
  const file = path.join(folder, STATE_FILE);
  const history = readJson(file, { version: 1, current: {}, moved: {} });
  if (history?.version !== 1 || !history.current || !history.moved) {
    throw new UserError(`${file}: not an address book this version can read`);
  }
  return history;
}

/** Brings the address book up to date with the notes. */
export function recordAddresses(history, notes) {
  const next = { version: 1, current: { ...history.current }, moved: { ...history.moved } };
  for (const note of notes) {
    if (!note.id) continue;
    const before = history.current[note.id];
    if (before && before !== note.address) next.moved[before] = note.address;
    next.current[note.id] = note.address;
  }
  return next;
}

export function saveHistory(folder, history) {
  if (Object.keys(history.current).length === 0) return;
  const file = path.join(folder, STATE_FILE);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, `${JSON.stringify(history, null, 2)}\n`);
}

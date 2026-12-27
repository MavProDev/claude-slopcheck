import crypto from 'node:crypto';
import fs from 'node:fs';

/** A problem the user can fix; shown without a stack trace. */
export class UserError extends Error {}

const ENTITIES = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };

export function escapeHtml(text) {
  return String(text).replace(/[&<>"']/g, (char) => ENTITIES[char]);
}

/** Lower-case words joined by hyphens. Accents go, other alphabets stay. */
export function slugify(text) {
  return text
    .toLowerCase()
    .normalize('NFKD')
    .replace(/[\u0300-\u036f]/g, '')
    .normalize('NFC')
    .replace(/[^\p{L}\p{N}\p{M}]+/gu, '-')
    .replace(/^-|-$/g, '');
}

/** The address of a path: each folder and the name are slugified on their own. */
export function slugifyPath(path) {
  return path
    .split('/')
    .filter((part) => part.trim() !== '')
    .map((part) => slugify(part) || 'note')
    .join('/');
}

/** Returns a function that numbers repeated names: a, a-2, a-3. */
export function uniqueNames() {
  const taken = new Set();
  return (name) => {
    let candidate = name;
    for (let n = 2; taken.has(candidate); n += 1) candidate = `${name}-${n}`;
    taken.add(candidate);
    return candidate;
  };
}

/** The URL of an address on the site. */
export function pageUrl(base, address) {
  return `${base}${encodeURI(address)}/`;
}

export function fingerprint(value) {
  const data = Buffer.isBuffer(value) ? value : JSON.stringify(value);
  return crypto.createHash('sha1').update(data).digest('hex');
}

/** Reads a JSON file, or returns the fallback if there is none. */
export function readJson(file, fallback) {
  let text;
  try {
    text = fs.readFileSync(file, 'utf8');
  } catch (error) {
    if (error.code === 'ENOENT') return fallback;
    throw error;
  }
  try {
    return JSON.parse(text);
  } catch (error) {
    throw new UserError(`${file}: not valid JSON (${error.message})`);
  }
}

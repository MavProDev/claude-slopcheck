import { pageUrl } from './util.js';

/**
 * Old address to current address, for the site as it is now. Aliases come
 * first, then the addresses that notes with an id have left behind.
 */
export function collectRedirects(notes, history) {
  const live = new Set(notes.map((note) => note.address));
  const redirects = new Map();
  const add = (from, to) => {
    if (live.has(from) || redirects.has(from)) return;
    redirects.set(from, to);
  };
  for (const note of notes) {
    for (const alias of note.aliases) add(alias, note.address);
  }
  const current = new Map(notes.map((note) => [note.id, note.address]));
  for (const [from, id] of Object.entries(history.moved)) {
    if (current.has(id)) add(from, current.get(id));
  }
  return redirects;
}

/** The same redirects as rules for hosts that read a _redirects file. */
export function redirectRules(redirects, base) {
  return [...redirects]
    .map(([from, to]) => `${pageUrl(base, from)} ${pageUrl(base, to)} 301\n`)
    .join('');
}

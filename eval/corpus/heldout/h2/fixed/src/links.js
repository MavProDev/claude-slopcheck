import path from 'node:path';
import { CODE_SPAN, WIKI_LINK, splitFences } from './markdown.js';

const plainName = (name) => name.trim().toLowerCase().normalize('NFC');

/**
 * Finds notes by the name in a [[link]]: the path without its ending, then
 * the file name, then the title. The first note in path order wins.
 */
export function noteFinder(notes) {
  const byPath = new Map();
  const byName = new Map();
  const byTitle = new Map();
  const add = (map, name, note) => {
    const key = plainName(name);
    if (!map.has(key)) map.set(key, note);
  };
  for (const note of notes) {
    const file = note.path.slice(0, -3);
    add(byPath, file, note);
    add(byName, path.posix.basename(file), note);
    add(byTitle, note.title, note);
  }
  return (name) => {
    const key = plainName(name);
    return byPath.get(key) ?? byName.get(key) ?? byTitle.get(key) ?? null;
  };
}

/** The names in a note's [[links]], in order. Code is not searched. */
export function linkNames(body) {
  const text = splitFences(body)
    .filter((part) => !part.code)
    .map((part) => part.lines.join('\n'))
    .join('\n');
  return [...text.matchAll(new RegExp(`${CODE_SPAN.source}|${WIKI_LINK.source}`, 'g'))]
    .filter((match) => match.groups.name !== undefined)
    .map((match) => match.groups.name.trim());
}

/** Who links to whom, and which links lead nowhere. */
export function linkGraph(notes) {
  const find = noteFinder(notes);
  const outgoing = new Map();
  const incoming = new Map(notes.map((note) => [note, []]));
  const broken = [];
  for (const note of notes) {
    const links = linkNames(note.body).map((name) => ({ name, target: find(name) }));
    outgoing.set(note, links);
    for (const target of new Set(links.map((link) => link.target))) {
      if (target && target !== note) incoming.get(target).push(note);
    }
    for (const { name, target } of links) {
      if (!target) broken.push({ note, name });
    }
  }
  return { find, outgoing, incoming, broken };
}

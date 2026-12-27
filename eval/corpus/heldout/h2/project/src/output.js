import fs from 'node:fs';
import path from 'node:path';
import { UserError, readJson } from './util.js';

export const MANIFEST_FILE = '.quire-manifest.json';

/** The files the last build left in the output folder, with fingerprints. */
export function loadManifest(out) {
  const file = path.join(out, MANIFEST_FILE);
  const manifest = readJson(file, { files: {} });
  if (!manifest?.files) throw new UserError(`${file}: not a list of files from quire`);
  return manifest.files;
}

function removeFile(out, file) {
  fs.rmSync(path.join(out, file), { force: true });
  let folder = path.dirname(path.join(out, file));
  while (folder !== out) {
    try {
      fs.rmdirSync(folder);
    } catch {
      break;
    }
    folder = path.dirname(folder);
  }
}

/** Refuses a set of files in which one would have to be a folder too. */
function checkPaths(outputs) {
  for (const file of outputs.keys()) {
    for (let parent = path.posix.dirname(file); parent !== '.'; parent = path.posix.dirname(parent)) {
      if (outputs.has(parent)) {
        throw new UserError(`"${parent}" would be both a file and a folder of the site`);
      }
    }
  }
}

/**
 * Makes the output folder match `outputs`, a map from path to
 * { fingerprint, content() }. Only files from an earlier build are removed.
 */
export function writeOutputs(out, outputs, { force = false } = {}) {
  checkPaths(outputs);
  const previous = loadManifest(out);
  const stale = Object.keys(previous).filter((file) => !outputs.has(file));
  for (const file of stale) removeFile(out, file);

  let written = 0;
  const files = {};
  for (const [file, { fingerprint, content }] of outputs) {
    const target = path.join(out, file);
    if (force || previous[file] !== fingerprint || !fs.existsSync(target)) {
      fs.mkdirSync(path.dirname(target), { recursive: true });
      fs.writeFileSync(target, content());
      written += 1;
    }
    files[file] = fingerprint;
  }
  fs.writeFileSync(path.join(out, MANIFEST_FILE), `${JSON.stringify({ files }, null, 2)}\n`);
  return { written, removed: stale.length };
}

/** Removes what quire wrote, and the output folder if that empties it. */
export function cleanOutputs(out) {
  const files = Object.keys(loadManifest(out));
  for (const file of files) removeFile(out, file);
  fs.rmSync(path.join(out, MANIFEST_FILE), { force: true });
  if (fs.existsSync(out) && fs.readdirSync(out).length === 0) fs.rmdirSync(out);
  return files.length;
}

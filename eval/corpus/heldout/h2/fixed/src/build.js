import fs from 'node:fs';
import path from 'node:path';
import { loadConfig, outputFolder } from './config.js';
import { linkGraph } from './links.js';
import { readNotes, scanFolder } from './notes.js';
import { writeOutputs } from './output.js';
import { STYLE, indexPage, notePage, redirectPage } from './pages.js';
import { collectRedirects, redirectRules } from './redirects.js';
import { loadHistory, recordAddresses, saveHistory } from './state.js';
import { UserError, fingerprint, pageUrl, readJson } from './util.js';

export const { version: VERSION } = readJson(new URL('../package.json', import.meta.url));

/** Reads a notes folder without writing anything. */
export function loadSite(folder, { out, drafts = false } = {}) {
  const config = loadConfig(folder);
  const outDir = outputFolder(folder, config, out);
  const files = scanFolder(folder, { ignore: config.ignore, out: outDir });
  const notes = readNotes(folder, files.notes, { drafts });
  return { config, outDir, notes, assets: files.assets, graph: linkGraph(notes) };
}

/** Stands for everything a note's page is made from. */
function noteFingerprint(note, { config, graph }) {
  const links = graph.outgoing.get(note).map(({ target }) => target && target.address);
  const backlinks = graph.incoming.get(note).map(({ address, title }) => [address, title]);
  return fingerprint([VERSION, config, note.path, note.source, links, backlinks]);
}

/** Every file of the site, as a map from path to fingerprint and content. */
function planOutputs(folder, site, redirects) {
  const { config, notes, assets } = site;
  const outputs = new Map();
  const add = (file, print, content) => {
    if (outputs.has(file)) throw new UserError(`two files of the site would be called "${file}"`);
    outputs.set(file, { fingerprint: print, content });
  };
  const addText = (file, text) => add(file, fingerprint(text), () => text);

  addText('index.html', indexPage(notes, config));
  addText('style.css', STYLE);
  for (const note of notes) {
    add(`${note.address}/index.html`, noteFingerprint(note, site), () => notePage(note, site));
  }
  for (const asset of assets) {
    const data = fs.readFileSync(path.join(folder, asset));
    add(asset, fingerprint(data), () => data);
  }
  for (const [from, to] of redirects) {
    addText(`${from}/index.html`, redirectPage(pageUrl(config.base, to)));
  }
  if (redirects.size > 0) addText('_redirects', redirectRules(redirects, config.base));
  return outputs;
}

export function buildSite(folder, { out, drafts, force } = {}) {
  const site = loadSite(folder, { out, drafts });
  const history = recordAddresses(loadHistory(folder), site.notes);
  const redirects = collectRedirects(site.notes, history);
  const outputs = planOutputs(folder, site, redirects);
  const { written, removed } = writeOutputs(site.outDir, outputs, { force });
  saveHistory(folder, history);
  return {
    out: site.outDir,
    notes: site.notes.length,
    redirects: redirects.size,
    broken: site.graph.broken,
    written,
    removed,
  };
}

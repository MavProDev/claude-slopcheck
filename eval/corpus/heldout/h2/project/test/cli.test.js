import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { completeConfig } from '../src/config.js';
import { exists, notesFolder, quire, read } from './support.js';

test('build reports what it did and warns about broken links', () => {
  const folder = notesFolder({ 'a.md': '[[Nowhere]]' });
  const result = quire('build', folder);
  assert.equal(result.code, 0);
  assert.match(result.out, /^1 note, 0 redirects: 3 files written, 0 removed/);
  assert.equal(result.err, 'warning: a.md: no note called "Nowhere"');
  assert.equal(quire('build', folder, '--quiet').out, '');
});

test('check exits with 1 for broken links and writes nothing', () => {
  const folder = notesFolder({ 'a.md': '[[b]] [[c]]', 'b.md': '' });
  const result = quire('check', folder);
  assert.equal(result.code, 1);
  assert.equal(result.out, 'a.md: no note called "c"\n1 broken link');
  assert.equal(quire('check', notesFolder({ 'a.md': '' })).code, 0);
  assert.deepEqual(fs.readdirSync(folder), ['a.md', 'b.md']);
});

test('list shows addresses and titles', () => {
  const folder = notesFolder({ 'a.md': '# One', 'later/b.md': '---\ndraft: true\ntitle: Two\n---\n' });
  assert.equal(quire('list', folder, '--drafts').out, '/a/        One\n/later/b/  Two');
});

test('new starts a note once', () => {
  const folder = notesFolder({});
  const { out } = quire('new', 'My "first" note', folder, '--in', 'sub', '--draft');
  assert.equal(out, path.join(folder, 'sub', 'my-first-note.md'));
  assert.match(read(folder, 'sub/my-first-note.md'), /^---\ntitle: "My "first" note"\nid: \S+\ndate: \d{4}-\d\d-\d\d\ndraft: true\n---\n/);
  assert.equal(quire('list', folder, '--drafts').out, '/sub/my-first-note/  My "first" note');
  assert.match(quire('new', 'My first note', folder, '--in', 'sub').err, /already exists/);
  assert.equal(quire('new', 'X', folder, '--in', '../up').code, 2);
});

test('clean removes only our files', () => {
  const folder = notesFolder({ 'a.md': 'A', '_site/mine.txt': 'M' });
  quire('build', folder);
  assert.equal(quire('clean', folder).code, 0);
  assert.deepEqual(fs.readdirSync(path.join(folder, '_site')), ['mine.txt']);
  assert.ok(exists(folder, 'a.md'));
});

test('mistakes on the command line exit with 2', () => {
  assert.equal(quire().code, 2);
  assert.equal(quire('bild').code, 2);
  assert.equal(quire('check', '--force').code, 2);
  assert.equal(quire('build', 'a', 'b').code, 2);
  assert.match(quire('build', '/no/such/folder').err, /no such folder/);
});

test('help and version', () => {
  assert.match(quire('--help').out, /^Usage: quire <command>/);
  assert.match(quire('build', '--help').out, /^Usage: quire build/);
  assert.equal(quire('help', 'clean').out, quire('clean', '-h').out);
  assert.match(quire('--version').out, /^\d+\.\d+\.\d+$/);
});

test('settings are checked and completed', () => {
  assert.equal(completeConfig({ base: '/n' }).base, '/n/');
  assert.equal(completeConfig({}).out, '_site');
  assert.throws(() => completeConfig({ order: 'size' }), /"order" must be "date" or "title"/);
  assert.throws(() => completeConfig({ ignore: '*.tmp' }), /"ignore" must be/);
  assert.throws(() => completeConfig([]), /expected an object/);
});

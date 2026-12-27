import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { buildSite } from '../src/build.js';
import { exists, notesFolder, read, write } from './support.js';

test('writes a page for each note, an index and the other files', () => {
  const folder = notesFolder({
    'garden/Tomato plants.md': '# Tomato plants\n\n![Red](red.png)',
    'garden/red.png': 'png',
    'Watering.md': 'Every day.',
  });
  const result = buildSite(folder);
  assert.equal(result.notes, 2);
  assert.match(read(folder, '_site/garden/tomato-plants/index.html'), /<img src="\/garden\/red.png" alt="Red">/);
  assert.match(read(folder, '_site/index.html'), /<a href="\/watering\/">Watering<\/a>/);
  assert.equal(read(folder, '_site/garden/red.png'), 'png');
});

test('drafts stay off the site', () => {
  const folder = notesFolder({
    'ready.md': 'Done.',
    'half-finished.md': '---\ndraft: true\n---\nNot yet.',
  });
  buildSite(folder);
  assert.ok(exists(folder, '_site/ready/index.html'));
  assert.ok(!exists(folder, '_site/half-finished/index.html'));
});

test('hidden, ignored and output folders are not read', () => {
  const folder = notesFolder({
    'quire.json': '{"ignore": ["*.tmp", "archive/old"], "out": "public"}',
    'a.md': 'A',
    'b.tmp': 'B',
    '_private/c.md': 'C',
    'archive/old/d.md': 'D',
    'archive/new/old.md': 'E',
  });
  buildSite(folder);
  assert.equal(buildSite(folder).notes, 2);
  assert.ok(!exists(folder, 'public/b.tmp'));
  assert.ok(exists(folder, 'public/archive/new/old/index.html'));
});

test('the index has the newest note first and undated notes last', () => {
  const folder = notesFolder({
    'a.md': '---\ndate: 2023-01-05\ntags: x\n---\n',
    'b.md': '',
    'c.md': '---\ndate: 2024-02-01\ntags: x\n---\n',
    'd.md': '---\ndate: 2023-01-05\n---\n',
  });
  buildSite(folder);
  const links = [...read(folder, '_site/index.html').matchAll(/<a href="\/(\w)\/">/g)].map((m) => m[1]);
  assert.deepEqual(links, ['c', 'a', 'd', 'b', 'c', 'a']);
});

test('names that clash are numbered', () => {
  const folder = notesFolder({ 'To do.md': 'one', 'to-do.md': 'two' });
  buildSite(folder);
  assert.match(read(folder, '_site/to-do/index.html'), /one/);
  assert.match(read(folder, '_site/to-do-2/index.html'), /two/);
});

test('a second build writes nothing, --force writes everything', () => {
  const folder = notesFolder({ 'a.md': '[[b]]', 'b.md': 'B' });
  const first = buildSite(folder);
  assert.equal(first.written, 4);
  assert.equal(buildSite(folder).written, 0);
  assert.equal(buildSite(folder, { force: true }).written, 4);
});

test('a page is written again when a note it links to moves', () => {
  const folder = notesFolder({ 'a.md': 'See [[Target]].', 'b.md': '# Target' });
  buildSite(folder);
  fs.renameSync(path.join(folder, 'b.md'), path.join(folder, 'c.md'));
  buildSite(folder);
  assert.match(read(folder, '_site/a/index.html'), /href="\/c\/"/);
});

test('files of an earlier build go, files of others stay', () => {
  const folder = notesFolder({ 'old/a.md': 'A', 'b.md': 'B' });
  buildSite(folder);
  write(folder, '_site/CNAME', 'example.org');
  fs.rmSync(path.join(folder, 'old'), { recursive: true });
  assert.equal(buildSite(folder).removed, 1);
  assert.ok(!exists(folder, '_site/old'));
  assert.ok(exists(folder, '_site/CNAME'));
});

test('a file that clashes with one of ours stops the build', () => {
  assert.throws(() => buildSite(notesFolder({ 'style.css': '' })), /style\.css/);
  assert.throws(() => buildSite(notesFolder({ 'a.md': '', a: '' })), /both a file and a folder/);
});

test('the output folder must not hold the notes', () => {
  const folder = notesFolder({ 'a.md': 'A' });
  assert.throws(() => buildSite(folder, { out: folder }), /must not be or contain/);
  assert.throws(() => buildSite(folder, { out: path.dirname(folder) }), /must not be or contain/);
});

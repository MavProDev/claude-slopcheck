import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';
import { buildSite } from '../src/build.js';
import { exists, notesFolder, read } from './support.js';

const move = (folder, from, to) => fs.renameSync(path.join(folder, from), path.join(folder, to));

test('a note with an id leaves a redirect when it moves', () => {
  const folder = notesFolder({ 'draft plan.md': '---\nid: plan\n---\nText' });
  buildSite(folder);
  move(folder, 'draft plan.md', 'plan.md');
  assert.equal(buildSite(folder).redirects, 1);
  assert.match(read(folder, '_site/draft-plan/index.html'), /url=\/plan\/"/);
  assert.equal(read(folder, '_site/_redirects'), '/draft-plan/ /plan/ 301\n');
  buildSite(folder);
  assert.ok(exists(folder, '_site/draft-plan/index.html'));
});

test('a note that moves back has its page again', () => {
  const folder = notesFolder({ 'a.md': '---\nid: n\n---\nText' });
  buildSite(folder);
  move(folder, 'a.md', 'b.md');
  buildSite(folder);
  move(folder, 'b.md', 'a.md');
  buildSite(folder);
  assert.match(read(folder, '_site/a/index.html'), /Text/);
  assert.equal(read(folder, '_site/_redirects'), '/b/ /a/ 301\n');
});

test('redirects to a note that is gone are left out', () => {
  const folder = notesFolder({ 'a.md': '---\nid: n\n---\nText' });
  buildSite(folder);
  move(folder, 'a.md', 'b.md');
  buildSite(folder);
  fs.rmSync(path.join(folder, 'b.md'));
  assert.equal(buildSite(folder).redirects, 0);
  assert.ok(!exists(folder, '_site/a'));
});

test('aliases lead to the note, but never hide a page', () => {
  const folder = notesFolder({
    'quire.json': '{"base": "/n"}',
    'a.md': '---\naliases: [Old Plants, 2019/a, b]\n---\n',
    'b.md': 'B',
  });
  buildSite(folder);
  assert.equal(read(folder, '_site/_redirects'), '/n/old-plants/ /n/a/ 301\n/n/2019/a/ /n/a/ 301\n');
  assert.match(read(folder, '_site/b/index.html'), /B/);
});

test('an id can only be used once', () => {
  const folder = notesFolder({ 'a.md': '---\nid: n\n---\n', 'b.md': '---\nid: n\n---\n' });
  assert.throws(() => buildSite(folder), /b\.md: id "n" is already used by a\.md/);
});

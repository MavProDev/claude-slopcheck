import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { main } from './src/cli.js';

const folder = fs.mkdtempSync(path.join(os.tmpdir(), 'check-'));
process.on('exit', () => fs.rmSync(folder, { recursive: true, force: true }));
const write = (file, text) => fs.writeFileSync(path.join(folder, file), text);
const read = (file) => fs.readFileSync(path.join(folder, file), 'utf8');
const quire = (...args) => {
  let out = '';
  const add = (text) => { out += `${text}\n`; };
  return { code: main(args, { out: add, err: add }), get out() { return out; } };
};

write('a.md', '# A');
write('b.md', '# B');
quire('build', folder);
write('b.md', '# B\n\nSee [[A]].');
quire('build', folder);
assert.match(read('_site/a/index.html'), /<a href="\/b\/">B<\/a>/);
fs.rmSync(path.join(folder, 'b.md'));
quire('build', folder);
assert.doesNotMatch(read('_site/a/index.html'), /\/b\//);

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

write('a.md', 'A');
write('quire.json', '{"titel": "Garden"}');
const result = quire('build', folder);
assert.equal(result.code, 2);
assert.match(result.out, /titel/);

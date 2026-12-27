'use strict';

const assert = require('node:assert/strict');
const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const test = require('node:test');

const root = path.join(__dirname, '..');
const program = path.join(root, 'bin', 'repcal.js');

/** The console examples of a document: each command with the output below it. */
function examples(text) {
  const found = [];
  for (const [, block] of text.matchAll(/```console\n(.*?)```/gs)) {
    for (const line of block.trimEnd().split('\n')) {
      if (line.startsWith('$ ')) found.push({ command: line.slice(2), output: '' });
      else found.at(-1).output += `${line}\n`;
    }
  }
  return found;
}

for (const file of ['README.md', 'docs/rules.md', 'docs/exceptions.md', 'docs/files.md']) {
  test(`the examples in ${file} are up to date`, (t) => {
    const directory = fs.mkdtempSync(path.join(os.tmpdir(), 'repcal-'));
    t.after(() => fs.rmSync(directory, { recursive: true }));
    const found = examples(fs.readFileSync(path.join(root, file), 'utf8'));
    assert.ok(found.length > 0);
    for (const { command, output } of found) {
      const script = `exec 2>&1; repcal() { "$NODE" "$PROGRAM" "$@"; }; ${command}`;
      const env = { PATH: process.env.PATH, NODE: process.execPath, PROGRAM: program };
      const result = spawnSync('sh', ['-c', script], { cwd: directory, env, encoding: 'utf8' });
      assert.equal(result.stdout, output, command);
    }
  });
}

'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const test = require('node:test');
const { loadCalendar } = require('../src');
const { run } = require('../src/cli');

const now = new Date(2025, 0, 6, 12);

/** A calendar file of its own for one test, and a function to run commands on it. */
function setUp(t) {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), 'repcal-'));
  t.after(() => fs.rmSync(directory, { recursive: true }));
  const file = path.join(directory, 'calendar.json');
  const repcal = (...args) => {
    const result = { out: '', err: '' };
    result.code = run(args, {
      env: { REPCAL_FILE: file },
      now,
      out: (text) => { result.out += text; },
      err: (text) => { result.err += text; },
    });
    return result;
  };
  return { directory, file, repcal };
}

const CHOIR = ['add', 'Choir', '--start', '2025-01-02', '--repeat', 'every thursday'];

test('ids are not used again', (t) => {
  const { repcal } = setUp(t);
  repcal(...CHOIR);
  assert.equal(repcal(...CHOIR).out, 'e2: Choir, every week on Thursday\n');
  assert.equal(repcal('remove', 'e2').out, 'removed e2: Choir\n');
  assert.equal(repcal(...CHOIR).out, 'e3: Choir, every week on Thursday\n');
  assert.equal(repcal('list').out, 'e1: Choir, every week on Thursday\ne3: Choir, every week on Thursday\n');
});

test('defaults for dates and agenda', (t) => {
  const { repcal } = setUp(t);
  repcal('add', 'Tea', '--start=2025-01-01', '--repeat=every day', '--at=16:00');
  const dates = (...args) => repcal('dates', 'e1', ...args).out.trimEnd().split('\n');
  assert.equal(dates().length, 10);
  assert.equal(dates()[0], '2025-01-06 Mon');
  assert.equal(dates('--to', '2025-01-31').length, 26);
  assert.equal(dates('--to', '2025-01-31', '--limit', '3').length, 3);
  const agenda = repcal('agenda').out.trimEnd().split('\n');
  assert.equal(agenda.length, 7);
  assert.equal(agenda[6], '2025-01-12 Sun  16:00    Tea (e1)');
  assert.equal(repcal('agenda', '--days', '1').out, '2025-01-06 Mon  16:00    Tea (e1)\n');
  assert.equal(repcal('try', 'every day').out.trimEnd().split('\n').length, 11);
});

test('nothing to show', (t) => {
  const { file, repcal } = setUp(t);
  assert.equal(repcal('list').out, 'no events\n');
  assert.equal(repcal('agenda').out, 'nothing planned\n');
  assert.equal(fs.existsSync(file), false);
});

test('--file goes before the environment', (t) => {
  const { directory, file, repcal } = setUp(t);
  const other = path.join(directory, 'other.json');
  assert.equal(repcal('--file', other, ...CHOIR).code, 0);
  assert.equal(fs.existsSync(file), false);
  assert.equal(loadCalendar(other).events[0].title, 'Choir');
});

test('events survive saving and loading', (t) => {
  const { file, repcal } = setUp(t);
  repcal('add', '--start', '2025-01-01', '--repeat', 'every month on the last friday', '--at', '09:30', '--minutes', '45', '--', '--draft');
  repcal('skip', 'e1', '2025-02-28');
  repcal('move', 'e1', '2025-01-31', '2025-01-30');
  repcal('extra', 'e1', '2025-02-14');
  const { uid, ...event } = loadCalendar(file).events[0];
  assert.match(uid, /^[0-9a-f-]{36}$/);
  assert.deepEqual(event, {
    id: 'e1',
    title: '--draft',
    start: '2025-01-01',
    rule: { freq: 'month', interval: 1, ordinals: [-1], weekday: 5 },
    at: '09:30',
    minutes: 45,
    skip: ['2025-02-28'],
    moves: [{ from: '2025-01-31', to: '2025-01-30' }],
    extra: ['2025-02-14'],
  });
});

test('saving keeps links and permissions', { skip: process.platform === 'win32' }, (t) => {
  const { directory, file, repcal } = setUp(t);
  repcal(...CHOIR);
  const real = path.join(directory, 'real.json');
  fs.renameSync(file, real);
  fs.chmodSync(real, 0o600);
  fs.symlinkSync(real, file);
  assert.equal(repcal(...CHOIR).code, 0);
  assert.ok(fs.lstatSync(file).isSymbolicLink());
  assert.equal(fs.statSync(real).mode & 0o777, 0o600);
  assert.equal(loadCalendar(real).events.length, 2);
  assert.deepEqual(fs.readdirSync(directory).sort(), ['calendar.json', 'real.json']);
});

test('a broken file is reported and left alone', (t) => {
  const { file, repcal } = setUp(t);
  const event = { id: 'e1', uid: 'u', title: 'x', start: '2025-01-01', repeat: 'every day' };
  const broken = [
    '{', '[]', '{"version": 2}',
    JSON.stringify({ version: 1, nextId: 1, events: [event] }),
    JSON.stringify({ version: 1, nextId: 2, events: [event, event] }),
    JSON.stringify({ version: 1, nextId: 2, events: [{ ...event, repeat: 'sometimes' }] }),
    JSON.stringify({ version: 1, nextId: 2, events: [{ ...event, skip: ['2024-12-31'] }] }),
    JSON.stringify({ version: 1, nextId: 2, events: [{ ...event, extra: '2025-01-01' }] }),
  ];
  for (const text of broken) {
    fs.writeFileSync(file, text);
    const result = repcal(...CHOIR);
    assert.equal(result.code, 1, text);
    assert.ok(result.err.startsWith(`repcal: ${file}: `), result.err);
    assert.equal(fs.readFileSync(file, 'utf8'), text);
  }
  fs.writeFileSync(file, JSON.stringify({ version: 1, nextId: 2, events: [event] }));
  assert.equal(repcal(...CHOIR).code, 0);
});

test('exit codes', (t) => {
  const { repcal } = setUp(t);
  repcal(...CHOIR);
  const usage = [
    ['frobnicate'], ['show'], ['show', 'e1', 'e2'], ['list', '--limit', '3'], ['dates', 'e1', '--limit'],
    ['dates', 'e1', '--limit', '0'], ['dates', 'e1', '--from', '--to'], ['add', 'x', '--start', '2025-01-01'],
    ['agenda', '--days', '3', '--to', '2025-02-01'], ['agenda', '--days', '3', '--days', '4'], ['--file', 'x.json'],
  ];
  for (const args of usage) assert.equal(repcal(...args).code, 2, args.join(' '));
  for (const args of [['show', 'e9'], ['skip', 'e1', '2025-01-03'], ['try', 'sometimes'], ['export', 'e1', 'e9']]) {
    const result = repcal(...args);
    assert.equal(result.code, 1, args.join(' '));
    assert.equal(result.out, '');
  }
});

test('export takes ids', (t) => {
  const { repcal } = setUp(t);
  repcal(...CHOIR);
  repcal(...CHOIR);
  const count = (...args) => repcal('export', ...args).out.match(/BEGIN:VEVENT/g).length;
  assert.deepEqual([count(), count('e2'), count('e2', 'e2')], [2, 1, 1]);
});

test('help', (t) => {
  const { repcal } = setUp(t);
  for (const args of [[], ['help'], ['--help'], ['-h']]) {
    const { code, out } = repcal(...args);
    assert.equal(code, 0);
    assert.match(out, /^Usage: repcal/);
  }
});

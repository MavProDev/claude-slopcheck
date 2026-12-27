'use strict';

const assert = require('node:assert/strict');
const test = require('node:test');
const {
  addDate, agenda, createEvent, moveDate, nextOccurrences, occurrencesBetween, restoreDate, skipDate,
} = require('../src');

const event = createEvent({ title: ' Choir ', start: '2025-03-06', repeat: 'every thursday' });
const datesOf = (changed, from, to) => occurrencesBetween(changed, from, to).map(({ date }) => date);

test('the example of the README', () => {
  const meeting = createEvent({ title: 'Team meeting', start: '2025-01-07', repeat: 'every second tuesday' });
  const changed = skipDate(meeting, '2025-01-21');
  assert.deepEqual(datesOf(changed, '2025-01-01', '2025-02-28'), ['2025-01-07', '2025-02-04', '2025-02-18']);
});

test('changing an event leaves the old one as it was', () => {
  const before = structuredClone(event);
  const changed = addDate(moveDate(skipDate(event, '2025-03-06'), '2025-03-13', '2025-03-14'), '2025-03-15');
  assert.deepEqual(event, before);
  assert.equal(changed.uid, event.uid);
  assert.equal(changed.title, 'Choir');
  assert.deepEqual(occurrencesBetween(changed, '2025-03-01', '2025-03-20'), [
    { date: '2025-03-14', movedFrom: '2025-03-13' },
    { date: '2025-03-15', extra: true },
    { date: '2025-03-20' },
  ]);
});

test('moves into and out of a period', () => {
  const away = moveDate(event, '2025-03-13', '2025-04-01');
  assert.deepEqual(datesOf(away, '2025-03-10', '2025-03-16'), []);
  assert.deepEqual(datesOf(away, '2025-04-01', '2025-04-01'), ['2025-04-01']);
  const early = moveDate(event, '2025-04-10', '2025-03-01');
  assert.deepEqual(datesOf(early, '2025-02-01', '2025-03-06'), ['2025-03-01', '2025-03-06']);
});

test('next occurrences mix the rule with moved and extra dates', () => {
  const changed = addDate(moveDate(event, '2025-05-01', '2025-03-08'), '2025-06-30');
  const next = (from, limit) => nextOccurrences(changed, from, limit).map(({ date }) => date);
  assert.deepEqual(next('2025-03-07', 3), ['2025-03-08', '2025-03-13', '2025-03-20']);
  assert.deepEqual(next('2025-04-24', 2), ['2025-04-24', '2025-05-08']);
  assert.deepEqual(next('2025-06-27', 2), ['2025-06-30', '2025-07-03']);
});

test('skipped and moved dates count towards the number of times', () => {
  const short = createEvent({ title: 'Course', start: '2025-03-06', repeat: 'every thursday 3 times' });
  const changed = addDate(moveDate(skipDate(short, '2025-03-06'), '2025-03-20', '2025-03-25'), '2025-03-31');
  assert.deepEqual(datesOf(changed, '2025-01-01', '2025-12-31'), ['2025-03-13', '2025-03-25', '2025-03-31']);
});

test('a date can be moved again, skipped and restored', () => {
  const moved = moveDate(event, '2025-03-13', '2025-03-14');
  assert.deepEqual(moveDate(moved, '2025-03-13', '2025-03-15').moves, [{ from: '2025-03-13', to: '2025-03-15' }]);
  const skipped = skipDate(moved, '2025-03-13');
  assert.deepEqual([skipped.skip, skipped.moves], [['2025-03-13'], []]);
  assert.deepEqual(restoreDate(skipped, '2025-03-13'), event);
  assert.deepEqual(restoreDate(addDate(event, '2025-03-14'), '2025-03-14'), event);
});

test('exceptions that are refused', () => {
  const skipped = skipDate(event, '2025-03-13');
  const reused = moveDate(skipped, '2025-03-20', '2025-03-13');
  const cases = [
    [() => skipDate(event, '2025-03-07'), /not a date of the rule/],
    [() => skipDate(skipped, '2025-03-13'), /already skipped/],
    [() => skipDate(addDate(event, '2025-03-07'), '2025-03-07'), /restore it instead/],
    [() => moveDate(skipped, '2025-03-13', '2025-03-14'), /restore it first/],
    [() => moveDate(event, '2025-03-13', '2025-03-20'), /already taken/],
    [() => moveDate(event, '2025-03-13', '2025-03-13'), /to itself/],
    [() => moveDate(event, '2025-03-13', '2025-02-30'), /does not exist/],
    [() => addDate(event, '2025-03-13'), /already a date of the rule/],
    [() => addDate(event, '2025-03-01'), /must come after/],
    [() => addDate(reused, '2025-03-13'), /already a date of the rule/],
    [() => restoreDate(reused, '2025-03-13'), /already taken/],
    [() => restoreDate(event, '2025-03-13'), /no exception/],
  ];
  for (const [attempt, message] of cases) assert.throws(attempt, { name: 'RepcalError', message });
});

test('fields that are refused', () => {
  const good = { title: 'Choir', start: '2025-03-06', repeat: 'every thursday' };
  const bad = [
    { title: ' ' }, { title: 'a\nb' }, { title: undefined }, { start: '2025-3-6' }, { start: '1899-12-31' },
    { at: '9:30' }, { at: '24:00' }, { minutes: 30 }, { at: '09:30', minutes: 1441 },
    { repeat: 'every day until 2025-03-05' }, { moves: [null] },
  ];
  for (const fields of bad) {
    assert.throws(() => createEvent({ ...good, ...fields }), { name: 'RepcalError' }, JSON.stringify(fields));
  }
});

test('the agenda goes by date, then time, then title', () => {
  const make = (title, at) => createEvent({ title, start: '2025-03-06', repeat: 'every day', at });
  const events = [make('b', '10:00'), make('late', '20:00'), make('a', '10:00'), make('whole day')];
  const entries = agenda(events, '2025-03-06', '2025-03-07').map(({ date, event: { title } }) => `${date} ${title}`);
  const order = ['whole day', 'a', 'b', 'late'];
  assert.deepEqual(entries, ['2025-03-06', '2025-03-07'].flatMap((date) => order.map((title) => `${date} ${title}`)));
  assert.throws(() => agenda(events, '2025-03-07', '2025-03-06'), /is after/);
});

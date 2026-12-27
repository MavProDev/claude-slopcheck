'use strict';

const assert = require('node:assert/strict');
const test = require('node:test');
const { describeRule, normalizeRule, parseRule, ruleDates } = require('../src');

const dates = (text, start, limit = 4) => [...ruleDates(parseRule(text), start).take(limit)];

const EXPECTED = [
  ['every 3 days', '2024-02-27', ['2024-02-27', '2024-03-01', '2024-03-04', '2024-03-07']],
  ['every weekday', '2025-01-03', ['2025-01-03', '2025-01-06', '2025-01-07', '2025-01-08']],
  ['every second tuesday', '2025-01-01', ['2025-01-14', '2025-01-28', '2025-02-11', '2025-02-25']],
  ['every 2 weeks on sun, mon', '2025-01-01', ['2025-01-05', '2025-01-13', '2025-01-19', '2025-01-27']],
  ['every week on monday', '1969-12-20', ['1969-12-22', '1969-12-29', '1970-01-05', '1970-01-12']],
  ['every month on the last day', '2024-01-31', ['2024-01-31', '2024-02-29', '2024-03-31', '2024-04-30']],
  ['every month on the 31st', '2025-01-01', ['2025-01-31', '2025-03-31', '2025-05-31', '2025-07-31']],
  ['every 5 months on the 1st', '2025-10-02', ['2026-03-01', '2026-08-01', '2027-01-01', '2027-06-01']],
  ['every month on the last friday', '2025-01-01', ['2025-01-31', '2025-02-28', '2025-03-28', '2025-04-25']],
  ['every month on the fifth friday', '2025-01-01', ['2025-01-31', '2025-05-30', '2025-08-29', '2025-10-31']],
  ['every month on the 1st and third monday', '2025-06-10', ['2025-06-16', '2025-07-07', '2025-07-21', '2025-08-04']],
  ['every year on 29 february', '2025-01-01', ['2028-02-29', '2032-02-29', '2036-02-29', '2040-02-29']],
  ['every 2 years on the 4th thursday of november', '2025-12-01', ['2027-11-25', '2029-11-22', '2031-11-27', '2033-11-24']],
];

for (const [text, start, expected] of EXPECTED) {
  test(`"${text}" from ${start}`, () => assert.deepEqual(dates(text, start), expected));
}

test('a date picked twice counts once', () => {
  assert.deepEqual(dates('every month on the 30th and last day for 3 times', '2025-04-01'),
    ['2025-04-30', '2025-05-30', '2025-05-31']);
});

test('ends', () => {
  assert.deepEqual(dates('every friday until 2025-01-17', '2025-01-01'), ['2025-01-03', '2025-01-10', '2025-01-17']);
  assert.deepEqual(dates('every friday until 2025-01-16', '2025-01-01'), ['2025-01-03', '2025-01-10']);
  assert.deepEqual(dates('every friday 2 times', '2025-01-01'), ['2025-01-03', '2025-01-10']);
  assert.deepEqual(dates('every day', '2199-12-30'), ['2199-12-30', '2199-12-31']);
});

test('gaps are filled from the start date', () => {
  const filled = (text) => describeRule(normalizeRule(parseRule(text), '2025-03-06'));
  assert.equal(filled('every other week'), 'every 2 weeks on Thursday');
  assert.equal(filled('every month'), 'every month on the 6th');
  assert.equal(filled('every year'), 'every year on the 6th of March');
});

test('different ways to write the same rule', () => {
  const same = [
    ['every Second TUESDAY', 'every other tue', 'every 2nd tuesday', 'every 2 weeks on tuesday'],
    ['every weekday', 'every mon, tue, wed, thu, and fri', 'every week on fri and mon and tue and wed and thu'],
    ['every month on the 1st and last day', 'every month on last and first day'],
    ['every year on 29 february', 'every year on feb 29', 'every year on the 29th of february'],
    ['every month on the 2nd friday 3 times', 'every month on the second fri for 3 times'],
  ];
  for (const [first, ...others] of same) {
    const normal = (text) => normalizeRule(parseRule(text), '2025-01-01');
    for (const other of others) assert.deepEqual(normal(other), normal(first), other);
  }
});

test('a described rule reads back to the same rule', () => {
  const rules = [
    { freq: 'day', interval: 12, count: 1 },
    { freq: 'week', interval: 2, weekdays: [5, 1, 2, 4, 3] },
    { freq: 'month', days: [-1, 1, 11, 21, 22, 23] },
    { freq: 'month', interval: 3, ordinals: [-1, 1], weekday: 7, until: '2030-01-01' },
    { freq: 'year', month: 5, days: [-1] },
  ];
  for (const rule of rules) {
    const normal = normalizeRule(rule, '2025-01-01');
    assert.deepEqual(normalizeRule(parseRule(describeRule(normal)), '2025-01-01'), normal);
  }
});

test('text that is not a rule', () => {
  const texts = [
    '', 'tuesday', 'every', 'every first monday', 'every 2 tuesdays', 'every month on the last',
    'every 2nd weekday', 'every month on the 2st', 'every tuesday and', 'every day for ever',
    'every year on the 5th', 'every day until', 'every day 3 times until 2025-01-01', 'every second tuesday of the month',
  ];
  for (const text of texts) {
    assert.throws(() => parseRule(text), { name: 'RepcalError', message: /^cannot read/ }, text);
  }
});

test('rules that make no sense', () => {
  const rules = [
    { freq: 'hour' }, { freq: 'day', interval: 0 }, { freq: 'day', interval: 1000 }, { freq: 'day', weekdays: [1] },
    { freq: 'week', weekdays: [] }, { freq: 'week', weekdays: [8] }, { freq: 'month', days: [32] },
    { freq: 'month', days: [1], ordinals: [1], weekday: 1 }, { freq: 'month', ordinals: [6], weekday: 1 },
    { freq: 'month', ordinals: [1] }, { freq: 'year', month: 2, days: [30] }, { freq: 'year', days: [3] },
    { freq: 'year', month: 3 }, { freq: 'day', count: 0 }, { freq: 'day', count: 2, until: '2025-02-01' },
    { freq: 'day', until: '2025-02-29' }, null,
  ];
  for (const rule of rules) {
    assert.throws(() => normalizeRule(rule, '2025-01-01'), { name: 'RepcalError' }, JSON.stringify(rule));
  }
});

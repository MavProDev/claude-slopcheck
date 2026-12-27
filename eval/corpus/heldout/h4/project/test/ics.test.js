'use strict';

const assert = require('node:assert/strict');
const test = require('node:test');
const { addDate, createEvent, moveDate, skipDate, toICalendar } = require('../src');

const now = new Date('2025-01-02T03:04:05.678Z');
const linesOf = (event) => toICalendar([event], now).split('\r\n');
const lineOf = (event, name) => linesOf(event).find((line) => line.startsWith(name));

test('a timed event with exceptions', () => {
  let event = createEvent({
    uid: 'u1', title: 'Choir; alto, tenor', start: '2025-03-03', repeat: 'every thursday until 2025-05-01', at: '19:30', minutes: 90,
  });
  event = addDate(moveDate(skipDate(event, '2025-03-13'), '2025-03-20', '2025-03-21'), '2025-03-25');
  assert.deepEqual(linesOf(event), [
    'BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//repcal//repcal//EN',
    'BEGIN:VEVENT', 'UID:u1', 'DTSTAMP:20250102T030405Z', 'DTSTART:20250306T193000',
    'RRULE:FREQ=WEEKLY;BYDAY=TH;UNTIL=20250501T193000',
    'EXDATE:20250313T193000', 'RDATE:20250325T193000',
    'DURATION:PT90M', 'SUMMARY:Choir\\; alto\\, tenor', 'END:VEVENT',
    'BEGIN:VEVENT', 'UID:u1', 'DTSTAMP:20250102T030405Z',
    'RECURRENCE-ID:20250320T193000', 'DTSTART:20250321T193000',
    'DURATION:PT90M', 'SUMMARY:Choir\\; alto\\, tenor', 'END:VEVENT',
    'END:VCALENDAR', '',
  ]);
});

test('rules', () => {
  const rule = (repeat) => lineOf(createEvent({ title: 'x', start: '2025-01-01', repeat }), 'RRULE');
  assert.equal(rule('every 3 days for 5 times'), 'RRULE:FREQ=DAILY;INTERVAL=3;COUNT=5');
  assert.equal(rule('every month on the 1st and last day'), 'RRULE:FREQ=MONTHLY;BYMONTHDAY=1,-1');
  assert.equal(rule('every month on the 2nd and last friday'), 'RRULE:FREQ=MONTHLY;BYDAY=2FR,-1FR');
  assert.equal(rule('every year on 29 february until 2040-01-01'), 'RRULE:FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=29;UNTIL=20400101');
});

test('all-day events use plain dates', () => {
  const event = skipDate(createEvent({ title: 'x', start: '2025-01-01', repeat: 'every day' }), '2025-01-02');
  assert.equal(lineOf(event, 'DTSTART'), 'DTSTART;VALUE=DATE:20250101');
  assert.equal(lineOf(event, 'EXDATE'), 'EXDATE;VALUE=DATE:20250102');
});

test('long lines are folded at 75 bytes', () => {
  const title = 'Übung für Flöte, Geige und Cello 🎻 '.repeat(8).trim();
  const text = toICalendar([createEvent({ title, start: '2025-01-01', repeat: 'every day' })], now);
  const lines = text.split('\r\n');
  assert.ok(lines.every((line) => Buffer.byteLength(line) <= 75));
  assert.ok(lines.some((line) => line.startsWith(' ')));
  assert.ok(text.replaceAll('\r\n ', '').includes(`SUMMARY:${title.replaceAll(',', '\\,')}\r\n`));
});

test('nothing to export', () => {
  assert.throws(() => toICalendar([], now), { name: 'RepcalError' });
});

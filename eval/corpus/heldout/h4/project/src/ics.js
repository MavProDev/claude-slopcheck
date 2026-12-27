'use strict';

const { RepcalError } = require('./errors');
const { ruleDates } = require('./expand');

const DAY_CODES = ['MO', 'TU', 'WE', 'TH', 'FR', 'SA', 'SU'];
const FREQUENCIES = { day: 'DAILY', week: 'WEEKLY', month: 'MONTHLY', year: 'YEARLY' };

function escapeText(text) {
  return text.replace(/[\\;,]/g, '\\$&');
}

/** Break a content line so that no line is longer than 75 bytes. */
function fold(line) {
  const parts = [];
  let part = '';
  let room = 75;
  for (const character of line) {
    const size = Buffer.byteLength(character);
    if (size > room) {
      parts.push(part);
      part = '';
      room = 74;
    }
    part += character;
    room -= size;
  }
  return [...parts, part].join('\r\n ');
}

function stamp(moment) {
  return moment.toISOString().replace(/[-:]|\.\d+/g, '');
}

function dateValue(event, date) {
  const day = date.replaceAll('-', '');
  return event.at === undefined ? day : `${day}T${event.at.replace(':', '')}00`;
}

function dateLine(name, event, dates) {
  const type = event.at === undefined ? ';VALUE=DATE' : '';
  return `${name}${type}:${dates.map((date) => dateValue(event, date)).join(',')}`;
}

function recurrence(event) {
  const { rule } = event;
  const parts = [`FREQ=${FREQUENCIES[rule.freq]}`];
  if (rule.interval > 1) parts.push(`INTERVAL=${rule.interval}`);
  if (rule.month) parts.push(`BYMONTH=${rule.month}`);
  if (rule.days) parts.push(`BYMONTHDAY=${rule.days.join(',')}`);
  if (rule.weekdays) parts.push(`BYDAY=${rule.weekdays.map((day) => DAY_CODES[day - 1]).join(',')}`);
  if (rule.ordinals) {
    parts.push(`BYDAY=${rule.ordinals.map((nth) => nth + DAY_CODES[rule.weekday - 1]).join(',')}`);
  }
  if (rule.count) parts.push(`COUNT=${rule.count}`);
  if (rule.until) parts.push(`UNTIL=${dateValue(event, rule.until)}`);
  return `RRULE:${parts.join(';')}`;
}

function component(event, now, dateLines) {
  const lines = ['BEGIN:VEVENT', `UID:${event.uid}`, `DTSTAMP:${stamp(now)}`, ...dateLines];
  if (event.minutes) lines.push(`DURATION:PT${event.minutes}M`);
  lines.push(`SUMMARY:${escapeText(event.title)}`);
  return [...lines, 'END:VEVENT'];
}

function eventLines(event, now) {
  const [first] = ruleDates(event.rule, event.start);
  const dates = [dateLine('DTSTART', event, [first]), recurrence(event)];
  if (event.skip.length) dates.push(dateLine('EXDATE', event, event.skip));
  if (event.extra.length) dates.push(dateLine('RDATE', event, event.extra));
  const moved = event.moves.flatMap(({ from, to }) => component(event, now, [
    dateLine('RECURRENCE-ID', event, [from]),
    dateLine('DTSTART', event, [to]),
  ]));
  return [...component(event, now, dates), ...moved];
}

/** An iCalendar file (RFC 5545) with the given events. */
function toICalendar(events, now = new Date()) {
  if (events.length === 0) throw new RepcalError('there are no events to export');
  const lines = [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//repcal//repcal//EN',
    ...events.flatMap((event) => eventLines(event, now)),
    'END:VCALENDAR',
  ];
  return lines.map((line) => `${fold(line)}\r\n`).join('');
}

module.exports = { toICalendar };

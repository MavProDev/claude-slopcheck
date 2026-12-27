'use strict';

const { parseDate } = require('./dates');
const { RepcalError } = require('./errors');
const { ruleDates } = require('./expand');

const byDate = (a, b) => (a.date < b.date ? -1 : 1);

function* regularDates(event, from) {
  const replaced = new Set([...event.skip, ...event.moves.map((move) => move.from)]);
  for (const date of ruleDates(event.rule, event.start)) {
    if (date >= from && !replaced.has(date)) yield { date };
  }
}

function placedDates(event, from) {
  const moved = event.moves.map((move) => ({ date: move.to, movedFrom: move.from }));
  const extra = event.extra.map((date) => ({ date, extra: true }));
  return [...moved, ...extra].filter(({ date }) => date >= from);
}

/** All occurrences from one date to another, both included, exceptions applied. */
function occurrencesBetween(event, from, to) {
  if (parseDate(from) > parseDate(to)) throw new RepcalError(`${from} is after ${to}`);
  const found = placedDates(event, from).filter(({ date }) => date <= to);
  for (const occurrence of regularDates(event, from)) {
    if (occurrence.date > to) break;
    found.push(occurrence);
  }
  return found.sort(byDate);
}

/** The first `limit` occurrences on or after a date, exceptions applied. */
function nextOccurrences(event, from, limit) {
  parseDate(from);
  const regular = regularDates(event, from).take(limit);
  return [...regular, ...placedDates(event, from)].sort(byDate).slice(0, limit);
}

/** Occurrences of many events, by date; all-day events first, then by time and title. */
function agenda(events, from, to) {
  const key = ({ date, event }) => [date, event.at ?? '', event.title].join('\n');
  return events
    .flatMap((event) => occurrencesBetween(event, from, to).map((found) => ({ ...found, event })))
    .sort((a, b) => (key(a) < key(b) ? -1 : Number(key(a) > key(b))));
}

module.exports = { agenda, nextOccurrences, occurrencesBetween };

'use strict';

const { randomUUID } = require('node:crypto');
const { parseDate } = require('./dates');
const { describeRule } = require('./describe');
const { RepcalError } = require('./errors');
const { ruleDates } = require('./expand');
const { parseRule } = require('./parse');
const { normalizeRule, wholeNumber } = require('./rule');

const MAX_MINUTES = 1440;

function checkText(value, what) {
  if (typeof value !== 'string' || /[\x00-\x1f\x7f]/.test(value)) {
    throw new RepcalError(`${what} must be text without control characters`);
  }
  return value;
}

function checkTime(at) {
  if (typeof at !== 'string' || !/^([01]\d|2[0-3]):[0-5]\d$/.test(at)) {
    throw new RepcalError(`"${at}" is not a time, expected HH:MM from 00:00 to 23:59`);
  }
  return at;
}

/** Those of the given dates that the event's rule produces. */
function onRule(event, dates) {
  const wanted = new Set(dates);
  const last = [...wanted].sort().at(-1);
  const found = new Set();
  if (last === undefined) return found;
  for (const date of ruleDates(event.rule, event.start)) {
    if (date > last) break;
    if (wanted.has(date)) found.add(date);
  }
  return found;
}

function checkExceptions(event) {
  const { skip, moves, extra } = event;
  const replaced = [...skip, ...moves.map((move) => move.from)];
  const placed = [...moves.map((move) => move.to), ...extra];
  [...replaced, ...placed].forEach(parseDate);
  const regular = onRule(event, [...replaced, ...placed]);

  for (const date of replaced) {
    if (!regular.has(date)) throw new RepcalError(`${date} is not a date of the rule`);
  }
  if (new Set(replaced).size < replaced.length) {
    throw new RepcalError('a date can be skipped or moved only once');
  }
  const [first] = ruleDates(event.rule, event.start);
  for (const date of extra) {
    if (regular.has(date)) throw new RepcalError(`${date} is already a date of the rule`);
    if (date < first) throw new RepcalError(`an extra date must come after the first date, ${first}`);
  }
  const taken = new Set([...regular].filter((date) => !replaced.includes(date)));
  for (const date of placed) {
    if (taken.has(date)) throw new RepcalError(`${date} is already taken by this event`);
    taken.add(date);
  }
  if (moves.some((move) => move.from === move.to)) {
    throw new RepcalError('a date cannot be moved to itself');
  }
}

/**
 * Build a checked event. `repeat` is the text of the rule, or a rule object.
 * The result is never changed in place: skipDate and friends return a new one.
 */
function createEvent(fields) {
  const { title, start, repeat, at, minutes, uid = randomUUID() } = fields;
  const { skip = [], moves = [], extra = [] } = fields;
  checkText(title, 'the title');
  if (title.trim() === '') throw new RepcalError('the title is empty');
  const rule = normalizeRule(typeof repeat === 'string' ? parseRule(repeat) : repeat, start);
  const event = {
    uid: checkText(uid, 'the uid'),
    title: title.trim(),
    start,
    rule,
    skip: [...skip].sort(),
    moves: moves.map((move) => ({ from: move?.from, to: move?.to })).sort((a, b) => (a.from < b.from ? -1 : 1)),
    extra: [...extra].sort(),
  };
  if (at !== undefined) event.at = checkTime(at);
  if (minutes !== undefined) {
    if (at === undefined) throw new RepcalError('an all-day event cannot have minutes');
    event.minutes = wholeNumber(minutes, 1, MAX_MINUTES, 'minutes');
  }
  if (ruleDates(rule, start).next().done) {
    throw new RepcalError(`"${describeRule(rule)}" has no dates from ${start} on`);
  }
  checkExceptions(event);
  return event;
}

function change(event, exceptions) {
  const { rule, ...rest } = event;
  return createEvent({ ...rest, repeat: rule, ...exceptions });
}

function skipDate(event, date) {
  if (event.skip.includes(date)) throw new RepcalError(`${date} is already skipped`);
  if (event.extra.includes(date)) throw new RepcalError(`${date} is an extra date, restore it instead`);
  return change(event, {
    skip: [...event.skip, date],
    moves: event.moves.filter((move) => move.from !== date),
  });
}

function moveDate(event, from, to) {
  if (event.skip.includes(from)) throw new RepcalError(`${from} is skipped, restore it first`);
  const others = event.moves.filter((move) => move.from !== from);
  return change(event, { moves: [...others, { from, to }] });
}

function addDate(event, date) {
  return change(event, { extra: [...event.extra, date] });
}

/** Forget the exception for a date, whichever kind it is. */
function restoreDate(event, date) {
  const without = {
    skip: event.skip.filter((skipped) => skipped !== date),
    moves: event.moves.filter((move) => move.from !== date),
    extra: event.extra.filter((added) => added !== date),
  };
  const restored = Object.keys(without).filter((kind) => without[kind].length < event[kind].length);
  if (restored.length === 0) throw new RepcalError(`${date} has no exception`);
  return change(event, without);
}

module.exports = { addDate, createEvent, moveDate, restoreDate, skipDate };

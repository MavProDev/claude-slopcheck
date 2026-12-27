'use strict';

const fs = require('node:fs');
const { describeRule } = require('./describe');
const { RepcalError } = require('./errors');
const { createEvent } = require('./event');

const VERSION = 1;
const ID = /^e([1-9]\d*)$/;

function toRecord({ id, uid, title, start, rule, at, minutes, skip, moves, extra }) {
  return { id, uid, title, start, repeat: describeRule(rule), at, minutes, skip, moves, extra };
}

function fromRecord(record) {
  if (!ID.test(record?.id)) throw new RepcalError('an event has no valid id');
  if (typeof record.uid !== 'string') throw new RepcalError(`${record.id}: the uid is missing`);
  if (typeof record.repeat !== 'string') throw new RepcalError(`${record.id}: repeat must be text`);
  for (const name of ['skip', 'moves', 'extra']) {
    if (!Array.isArray(record[name] ?? [])) throw new RepcalError(`${record.id}: ${name} must be a list`);
  }
  try {
    return { id: record.id, ...createEvent(record) };
  } catch (error) {
    if (error instanceof RepcalError) throw new RepcalError(`${record.id}: ${error.message}`);
    throw error;
  }
}

function fromJson(text) {
  let data;
  try {
    data = JSON.parse(text);
  } catch {
    throw new RepcalError('not valid JSON');
  }
  if (data?.version !== VERSION) throw new RepcalError(`expected "version": ${VERSION}`);
  if (!Array.isArray(data.events)) throw new RepcalError('"events" must be a list');
  const events = data.events.map(fromRecord);
  if (new Set(events.map((event) => event.id)).size < events.length) {
    throw new RepcalError('two events have the same id');
  }
  const highest = Math.max(0, ...events.map((event) => Number(ID.exec(event.id)[1])));
  if (!Number.isSafeInteger(data.nextId) || data.nextId <= highest) {
    throw new RepcalError(`"nextId" must be a whole number above ${highest}`);
  }
  return { nextId: data.nextId, events };
}

/** Read a calendar. A file that does not exist is an empty calendar. */
function loadCalendar(file) {
  let text;
  try {
    text = fs.readFileSync(file, 'utf8');
  } catch (error) {
    if (error.code === 'ENOENT') return { nextId: 1, events: [] };
    throw new RepcalError(`cannot read ${file}: ${error.message}`);
  }
  try {
    return fromJson(text);
  } catch (error) {
    if (error instanceof RepcalError) throw new RepcalError(`${file}: ${error.message}`);
    throw error;
  }
}

/** Write a calendar to a temporary file beside the old one, then swap them. */
function saveCalendar(file, calendar) {
  const data = { version: VERSION, nextId: calendar.nextId, events: calendar.events.map(toRecord) };
  let temporary;
  try {
    const exists = fs.existsSync(file);
    const target = exists ? fs.realpathSync(file) : file;
    temporary = `${target}.${process.pid}.tmp`;
    fs.writeFileSync(temporary, `${JSON.stringify(data, null, 2)}\n`);
    if (exists) fs.chmodSync(temporary, fs.statSync(target).mode);
    fs.renameSync(temporary, target);
  } catch (error) {
    if (temporary) fs.rmSync(temporary, { force: true });
    throw new RepcalError(`cannot write ${file}: ${error.message}`);
  }
}

function findEvent(calendar, id) {
  const event = calendar.events.find((candidate) => candidate.id === id);
  if (!event) throw new RepcalError(`there is no event ${id}`);
  return event;
}

/** Add an event under the next free id. Returns the new calendar and event. */
function insertEvent(calendar, fields) {
  const event = { id: `e${calendar.nextId}`, ...createEvent(fields) };
  return { event, calendar: { nextId: calendar.nextId + 1, events: [...calendar.events, event] } };
}

function replaceEvent(calendar, id, changed) {
  findEvent(calendar, id);
  const events = calendar.events.map((event) => (event.id === id ? { ...changed, id } : event));
  return { ...calendar, events };
}

function removeEvent(calendar, id) {
  findEvent(calendar, id);
  return { ...calendar, events: calendar.events.filter((event) => event.id !== id) };
}

module.exports = { findEvent, insertEvent, loadCalendar, removeEvent, replaceEvent, saveCalendar };

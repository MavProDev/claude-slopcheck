'use strict';

const { describeRule } = require('./describe');
const { RepcalError } = require('./errors');
const { addDate, createEvent, moveDate, restoreDate, skipDate } = require('./event');
const { ruleDates } = require('./expand');
const { toICalendar } = require('./ics');
const { agenda, nextOccurrences, occurrencesBetween } = require('./occurrences');
const { parseRule } = require('./parse');
const { normalizeRule } = require('./rule');
const { loadCalendar, saveCalendar } = require('./store');

module.exports = {
  RepcalError,
  // rules
  describeRule, normalizeRule, parseRule, ruleDates,
  // events
  addDate, createEvent, moveDate, restoreDate, skipDate,
  // occurrences
  agenda, nextOccurrences, occurrencesBetween,
  // files
  loadCalendar, saveCalendar, toICalendar,
};

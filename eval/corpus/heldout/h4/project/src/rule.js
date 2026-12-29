'use strict';

const { MONTHS, daysInMonth, parseDate, partsOf, weekdayOf } = require('./dates');
const { RepcalError } = require('./errors');

const MAX_INTERVAL = 999;
const MAX_COUNT = 9999;
const LAST = -1;

const FIELDS = {
  day: [],
  week: ['weekdays'],
  month: ['days', 'ordinals', 'weekday'],
  year: ['month', 'days', 'ordinals', 'weekday'],
};
const COMMON_FIELDS = ['freq', 'interval', 'count', 'until'];

function wholeNumber(value, min, max, what) {
  if (!Number.isInteger(value) || value < min || value > max) {
    throw new RepcalError(`${what} must be a whole number from ${min} to ${max}`);
  }
  return value;
}

/** Sorted, without repeats, and with "last" at the end. */
function positions(values, max, what) {
  if (!Array.isArray(values) || values.length === 0) {
    throw new RepcalError(`${what} must be a list with at least one entry`);
  }
  for (const value of values) {
    if (value !== LAST) wholeNumber(value, 1, max, `each of ${what}`);
  }
  const rank = (value) => (value === LAST ? max + 1 : value);
  return [...new Set(values)].sort((a, b) => rank(a) - rank(b));
}

function checkFields(rule) {
  if (rule === null || typeof rule !== 'object') throw new RepcalError('a rule must be an object');
  if (!Object.hasOwn(FIELDS, rule.freq)) {
    throw new RepcalError(`freq must be one of ${Object.keys(FIELDS).join(', ')}`);
  }
  const allowed = [...COMMON_FIELDS, ...FIELDS[rule.freq]];
  for (const name of Object.keys(rule)) {
    if (rule[name] !== undefined && !allowed.includes(name)) {
      throw new RepcalError(`a rule by ${rule.freq} cannot have "${name}"`);
    }
  }
}

function normalizeEnd(rule) {
  if (rule.count !== undefined && rule.until !== undefined) {
    throw new RepcalError('a rule ends after a count or on a date, not both');
  }
  if (rule.count !== undefined) return { count: wholeNumber(rule.count, 1, MAX_COUNT, 'count') };
  if (rule.until !== undefined) {
    parseDate(rule.until);
    return { until: rule.until };
  }
  return {};
}

function normalizeMonthPart(rule, startParts) {
  const byWeekday = rule.ordinals !== undefined || rule.weekday !== undefined;
  if (byWeekday && rule.days !== undefined) {
    throw new RepcalError('a rule uses days or a weekday of the month, not both');
  }
  if (byWeekday) {
    return {
      ordinals: positions(rule.ordinals, 5, 'ordinals'),
      weekday: wholeNumber(rule.weekday, 1, 7, 'weekday'),
    };
  }
  return { days: positions(rule.days ?? [startParts.day], 31, 'days') };
}

/** A yearly rule names both the month and the day in it, or neither. */
function normalizeYearPart(rule, startParts) {
  const hasDay = (rule.days ?? rule.ordinals ?? rule.weekday) !== undefined;
  if (hasDay !== (rule.month !== undefined)) {
    throw new RepcalError('a yearly rule needs both a month and a day, or neither');
  }
  const month = wholeNumber(rule.month ?? startParts.month, 1, 12, 'month');
  const part = normalizeMonthPart(rule, startParts);
  const missing = part.days?.find((day) => day > daysInMonth(2000, month));
  if (missing !== undefined) throw new RepcalError(`${MONTHS[month - 1]} never has ${missing} days`);
  return { month, ...part };
}

/**
 * Check a rule and fill in what it leaves open from the start date: the
 * weekday of a weekly rule, the day of a monthly one, day and month of a
 * yearly one.
 */
function normalizeRule(rule, start) {
  checkFields(rule);
  const startDay = parseDate(start);
  const startParts = partsOf(startDay);
  const result = {
    freq: rule.freq,
    interval: wholeNumber(rule.interval ?? 1, 1, MAX_INTERVAL, 'interval'),
  };
  if (rule.freq === 'week') {
    const weekdays = rule.weekdays ?? [weekdayOf(startDay)];
    if (!Array.isArray(weekdays) || weekdays.length === 0) {
      throw new RepcalError('weekdays must be a list with at least one entry');
    }
    weekdays.forEach((day) => wholeNumber(day, 1, 7, 'each of weekdays'));
    result.weekdays = [...new Set(weekdays)].sort();
  }
  if (rule.freq === 'month') Object.assign(result, normalizeMonthPart(rule, startParts));
  if (rule.freq === 'year') Object.assign(result, normalizeYearPart(rule, startParts));
  return Object.assign(result, normalizeEnd(rule));
}

module.exports = { LAST, normalizeRule, wholeNumber };

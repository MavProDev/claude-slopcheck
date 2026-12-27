'use strict';

const { LAST_DAY, dayNumber, daysInMonth, formatDate, parseDate, partsOf, weekdayOf } = require('./dates');
const { LAST, normalizeRule } = require('./rule');

function weekdayInMonth(year, month, nth, weekday) {
  const length = daysInMonth(year, month);
  if (nth === LAST) {
    const lastWeekday = weekdayOf(dayNumber(year, month, length));
    return length - (lastWeekday - weekday + 7) % 7;
  }
  const firstWeekday = weekdayOf(dayNumber(year, month, 1));
  return 1 + (weekday - firstWeekday + 7) % 7 + (nth - 1) * 7;
}

/** Day numbers a rule picks in one month, in order. */
function datesInMonth(rule, year, month) {
  const length = daysInMonth(year, month);
  const days = rule.days
    ? rule.days.map((day) => (day === LAST ? length : day))
    : rule.ordinals.map((nth) => weekdayInMonth(year, month, nth, rule.weekday));
  const existing = new Set(days.filter((day) => day <= length));
  return [...existing].sort((a, b) => a - b).map((day) => dayNumber(year, month, day));
}

/**
 * The period `offset` days, weeks, months or years after the one the start
 * date is in: its first day, and the dates the rule picks in it.
 */
function period(rule, start, offset) {
  if (rule.freq === 'day') return { first: start + offset, dates: [start + offset] };
  if (rule.freq === 'week') {
    const monday = start - weekdayOf(start) + 1 + offset * 7;
    return { first: monday, dates: rule.weekdays.map((day) => monday + day - 1) };
  }
  const { year, month } = partsOf(start);
  if (rule.freq === 'year') {
    return {
      first: dayNumber(year + offset, 1, 1),
      dates: datesInMonth(rule, year + offset, rule.month),
    };
  }
  const index = month - 1 + offset;
  const inYear = year + Math.floor(index / 12);
  const inMonth = index % 12 + 1;
  return { first: dayNumber(inYear, inMonth, 1), dates: datesInMonth(rule, inYear, inMonth) };
}

/** Every date of a rule from `start` on, in order, as YYYY-MM-DD. */
function* ruleDates(rule, start) {
  const full = normalizeRule(rule, start);
  const startDay = parseDate(start);
  const end = full.until === undefined ? LAST_DAY : parseDate(full.until);
  let found = 0;
  for (let offset = 0; ; offset += full.interval) {
    const { first, dates } = period(full, startDay, offset);
    if (first > end) return;
    for (const date of dates) {
      if (date > end) return;
      if (date < startDay) continue;
      yield formatDate(date);
      found += 1;
      if (found === full.count) return;
    }
  }
}

module.exports = { ruleDates };

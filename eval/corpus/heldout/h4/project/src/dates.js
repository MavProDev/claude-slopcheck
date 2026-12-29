'use strict';

const { RepcalError } = require('./errors');

// Dates travel through the library as YYYY-MM-DD strings. Arithmetic is done
// on day numbers: whole days since 1970-01-01, negative before that.

const MS_PER_DAY = 86400000;
const FIRST_YEAR = 1900;
const LAST_YEAR = 2199;

const WEEKDAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
const MONTHS = [
  'January', 'February', 'March', 'April', 'May', 'June',
  'July', 'August', 'September', 'October', 'November', 'December',
];

function dayNumber(year, month, day) {
  return Date.UTC(year, month - 1, day) / MS_PER_DAY;
}

function daysInMonth(year, month) {
  return new Date(Date.UTC(year, month, 0)).getUTCDate();
}

function parseDate(text) {
  const match = typeof text === 'string' && /^(\d{4})-(\d{2})-(\d{2})$/.exec(text);
  if (!match) throw new RepcalError(`"${text}" is not a date, expected YYYY-MM-DD`);
  const [year, month, day] = match.slice(1).map(Number);
  if (month < 1 || month > 12 || day < 1 || day > daysInMonth(year, month)) {
    throw new RepcalError(`${text} does not exist`);
  }
  if (year < FIRST_YEAR || year > LAST_YEAR) {
    throw new RepcalError(`${text} is outside the years ${FIRST_YEAR} to ${LAST_YEAR}`);
  }
  return dayNumber(year, month, day);
}

function formatDate(number) {
  return new Date(number * MS_PER_DAY).toISOString().slice(0, 10);
}

/** ISO weekday of a day number: 1 is Monday, 7 is Sunday. */
function weekdayOf(number) {
  return ((number + 3) % 7 + 7) % 7 + 1;
}

/** Year, month (1 to 12) and day of a day number. */
function partsOf(number) {
  const date = new Date(number * MS_PER_DAY);
  return { year: date.getUTCFullYear(), month: date.getUTCMonth() + 1, day: date.getUTCDate() };
}

function addDays(text, days) {
  return formatDate(parseDate(text) + days);
}

/** The calendar date of a moment, on the clock of this computer. */
function localDate(moment) {
  return formatDate(dayNumber(moment.getFullYear(), moment.getMonth() + 1, moment.getDate()));
}

const LAST_DAY = dayNumber(LAST_YEAR, 12, 31);

module.exports = {
  LAST_DAY, MONTHS, WEEKDAYS,
  addDays, dayNumber, daysInMonth, formatDate, localDate, parseDate, partsOf, weekdayOf,
};

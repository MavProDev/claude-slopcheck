'use strict';

const { monthNumber, ordinalNumber, weekdayNumber } = require('./describe');
const { RepcalError } = require('./errors');
const { LAST } = require('./rule');

class Reader {
  constructor(text) {
    this.text = text;
    this.tokens = text.toLowerCase().match(/,|[^\s,]+/g) ?? [];
    this.position = 0;
  }

  peek() {
    return this.tokens[this.position];
  }

  accept(...words) {
    if (!words.includes(this.peek())) return false;
    this.position += 1;
    return true;
  }

  /** Take the next word if `convert` makes something of it. */
  take(convert) {
    const word = this.peek();
    const value = word === undefined ? undefined : convert(word);
    if (value !== undefined) this.position += 1;
    return value;
  }

  need(convert, expected) {
    return this.take(convert) ?? this.fail(expected);
  }

  list(readItem) {
    const items = [readItem()];
    for (;;) {
      const comma = this.accept(',');
      const and = this.accept('and');
      if (!comma && !and) return items;
      items.push(readItem());
    }
  }

  fail(expected) {
    const found = this.peek() === undefined ? 'the end' : `"${this.peek()}"`;
    throw new RepcalError(`cannot read "${this.text}": expected ${expected}, found ${found}`);
  }
}

const number = (word) => (/^\d+$/.test(word) ? Number(word) : undefined);
const unit = (word) => /^(day|week|month|year)s?$/.exec(word)?.[1];
const position = (word) => (word === 'last' ? LAST : ordinalNumber(word) ?? number(word));

function readWeekdays(reader) {
  return reader.list(() => reader.need(weekdayNumber, 'a weekday'));
}

/** "the 1st and 15th", "the last day", "the first and third monday". */
function readMonthPart(reader) {
  const found = reader.list(() => {
    reader.accept('the');
    return reader.need(position, 'a day such as "15th" or "last day"');
  });
  const weekday = reader.take(weekdayNumber);
  if (weekday !== undefined) return { ordinals: found, weekday };
  if (!reader.accept('day') && found.includes(LAST)) reader.fail('"day" or a weekday after "last"');
  return { days: found };
}

/** "29 february", "february 29", "the 4th thursday of november". */
function readYearPart(reader) {
  const leading = reader.take(monthNumber);
  if (leading !== undefined) {
    return { month: leading, days: [reader.need(position, 'a day of the month')] };
  }
  const part = readMonthPart(reader);
  reader.accept('of');
  return { month: reader.need(monthNumber, 'a month'), ...part };
}

function readFrequency(reader) {
  if (reader.accept('weekday')) return { freq: 'week', interval: 1, weekdays: [1, 2, 3, 4, 5] };

  const amount = reader.take(number);
  let nth;
  if (amount === undefined) nth = reader.accept('other') ? 2 : reader.take(ordinalNumber);
  if (nth === 1) throw new RepcalError(`cannot read "${reader.text}": "every first" is not a repeat`);
  const interval = amount ?? nth ?? 1;

  if (amount === undefined && weekdayNumber(reader.peek() ?? '') !== undefined) {
    return { freq: 'week', interval, weekdays: readWeekdays(reader) };
  }
  const freq = reader.need(unit, 'day, week, month, year or a weekday');
  if (freq === 'day' || !reader.accept('on')) return { freq, interval };
  if (freq === 'week') return { freq, interval, weekdays: readWeekdays(reader) };
  return { freq, interval, ...(freq === 'month' ? readMonthPart(reader) : readYearPart(reader)) };
}

function readEnd(reader) {
  if (reader.accept('until')) return { until: reader.need((word) => word, 'a date') };
  const required = reader.accept('for');
  const count = reader.take(number);
  if (count === undefined) return required ? reader.fail('a number of times') : {};
  if (!reader.accept('times', 'time')) reader.fail('"times"');
  return { count };
}

/** Turn text such as "every second tuesday until 2025-12-31" into a rule. */
function parseRule(text) {
  const reader = new Reader(String(text));
  if (!reader.accept('every')) reader.fail('"every"');
  const rule = { ...readFrequency(reader), ...readEnd(reader) };
  if (reader.peek() !== undefined) reader.fail('the end');
  return rule;
}

module.exports = { parseRule };

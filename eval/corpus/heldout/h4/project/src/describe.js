'use strict';

const { MONTHS, WEEKDAYS } = require('./dates');
const { LAST } = require('./rule');

const WORKING_WEEK = '1,2,3,4,5';
const ORDINAL_WORDS = ['first', 'second', 'third', 'fourth', 'fifth'];

function ordinal(number) {
  if (number === LAST) return 'last';
  const teen = number % 100 >= 11 && number % 100 <= 13;
  const suffix = teen ? 'th' : { 1: 'st', 2: 'nd', 3: 'rd' }[number % 10] ?? 'th';
  return `${number}${suffix}`;
}

/** 1-based position of a full name or its first three letters, or undefined. */
function lookUp(names, word) {
  const lower = names.map((name) => name.toLowerCase());
  const index = lower.findIndex((name) => word === name || word === name.slice(0, 3));
  return index < 0 ? undefined : index + 1;
}

const weekdayNumber = (word) => lookUp(WEEKDAYS, word);
const monthNumber = (word) => lookUp(MONTHS, word);

/** 3 for "third" and "3rd", undefined for anything else. */
function ordinalNumber(word) {
  const index = ORDINAL_WORDS.indexOf(word);
  if (index >= 0) return index + 1;
  const number = parseInt(word, 10);
  return number > 0 && ordinal(number) === word ? number : undefined;
}

/** "a", "a and b", "a, b and c". */
function joinWords(words) {
  if (words.length < 2) return words.join('');
  return `${words.slice(0, -1).join(', ')} and ${words.at(-1)}`;
}

function monthPart(rule) {
  const names = joinWords((rule.days ?? rule.ordinals).map(ordinal));
  if (rule.weekday !== undefined) return `the ${names} ${WEEKDAYS[rule.weekday - 1]}`;
  return rule.days.includes(LAST) ? `the ${names} day` : `the ${names}`;
}

function repeatPart(rule) {
  const every = rule.interval === 1 ? `every ${rule.freq}` : `every ${rule.interval} ${rule.freq}s`;
  if (rule.freq === 'day') return every;
  if (rule.freq === 'week') {
    if (rule.interval === 1 && rule.weekdays.join() === WORKING_WEEK) return 'every weekday';
    return `${every} on ${joinWords(rule.weekdays.map((day) => WEEKDAYS[day - 1]))}`;
  }
  const part = `${every} on ${monthPart(rule)}`;
  return rule.freq === 'year' ? `${part} of ${MONTHS[rule.month - 1]}` : part;
}

/** The text of a normalized rule. parseRule reads it back to the same rule. */
function describeRule(rule) {
  const text = repeatPart(rule);
  if (rule.until !== undefined) return `${text} until ${rule.until}`;
  if (rule.count !== undefined) return `${text} for ${rule.count} ${rule.count === 1 ? 'time' : 'times'}`;
  return text;
}

module.exports = { describeRule, monthNumber, ordinalNumber, weekdayNumber };

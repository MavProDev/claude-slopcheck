'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { checkArgs, numberOption, parseArgs } = require('./args');
const { WEEKDAYS, addDays, localDate, parseDate, weekdayOf } = require('./dates');
const { describeRule } = require('./describe');
const { RepcalError, UsageError } = require('./errors');
const { addDate, createEvent, moveDate, restoreDate, skipDate } = require('./event');
const { toICalendar } = require('./ics');
const { agenda, nextOccurrences, occurrencesBetween } = require('./occurrences');
const store = require('./store');

const HELP_FILE = path.join(__dirname, 'help.txt');
const DEFAULT_LIMIT = 10;
const DEFAULT_DAYS = 7;

const withWeekday = (date) => `${date} ${WEEKDAYS[weekdayOf(parseDate(date)) - 1].slice(0, 3)}`;

function occurrenceLine({ date, movedFrom, extra }) {
  if (movedFrom) return `${withWeekday(date)}  moved from ${movedFrom}`;
  return extra ? `${withWeekday(date)}  extra` : withWeekday(date);
}

function printDates(context, occurrences) {
  if (occurrences.length === 0) context.print('no dates');
  occurrences.forEach((occurrence) => context.print(occurrenceLine(occurrence)));
}

function timeText({ at, minutes }) {
  if (at === undefined) return 'all day';
  return minutes === undefined ? at : `${at}, ${minutes} minutes`;
}

function add(context, [title], options) {
  for (const name of ['start', 'repeat']) {
    if (options[name] === undefined) throw new UsageError(`"add" needs --${name}`);
  }
  const { start, repeat, at } = options;
  const minutes = numberOption(options, 'minutes');
  const { event, calendar } = store.insertEvent(context.load(), { title, start, repeat, at, minutes });
  context.save(calendar);
  context.print(`${event.id}: ${event.title}, ${describeRule(event.rule)}`);
}

function list(context) {
  const { events } = context.load();
  if (events.length === 0) context.print('no events');
  events.forEach((event) => context.print(`${event.id}: ${event.title}, ${describeRule(event.rule)}`));
}

function show(context, [id]) {
  const event = store.findEvent(context.load(), id);
  context.print(event.title);
  context.print(`  start    ${event.start}`);
  context.print(`  repeat   ${describeRule(event.rule)}`);
  context.print(`  time     ${timeText(event)}`);
  event.skip.forEach((date) => context.print(`  skipped  ${date}`));
  event.moves.forEach(({ from, to }) => context.print(`  moved    ${from} to ${to}`));
  event.extra.forEach((date) => context.print(`  extra    ${date}`));
}

function dates(context, [id], options) {
  const event = store.findEvent(context.load(), id);
  const from = options.from ?? context.today;
  const limit = numberOption(options, 'limit', options.to === undefined ? DEFAULT_LIMIT : Infinity);
  const found = options.to === undefined
    ? nextOccurrences(event, from, limit)
    : occurrencesBetween(event, from, options.to).slice(0, limit);
  printDates(context, found);
}

function showAgenda(context, words, options) {
  if (options.to !== undefined && options.days !== undefined) {
    throw new UsageError('give --to or --days, not both');
  }
  const from = options.from ?? context.today;
  const to = options.to ?? addDays(from, numberOption(options, 'days', DEFAULT_DAYS) - 1);
  const entries = agenda(context.load().events, from, to);
  if (entries.length === 0) context.print('nothing planned');
  for (const { date, event } of entries) {
    context.print(`${withWeekday(date)}  ${(event.at ?? 'all day').padEnd(7)}  ${event.title} (${event.id})`);
  }
}

/** A command that changes one event: skip, move, extra or restore. */
function changing(apply, report) {
  return (context, [id, ...given]) => {
    const calendar = context.load();
    const changed = apply(store.findEvent(calendar, id), ...given);
    context.save(store.replaceEvent(calendar, id, changed));
    context.print(`${id}: ${report(...given)}`);
  };
}

function remove(context, [id]) {
  const calendar = context.load();
  const { title } = store.findEvent(calendar, id);
  context.save(store.removeEvent(calendar, id));
  context.print(`removed ${id}: ${title}`);
}

function exportEvents(context, ids) {
  const calendar = context.load();
  const events = ids.length === 0
    ? calendar.events
    : [...new Set(ids)].map((id) => store.findEvent(calendar, id));
  context.out(toICalendar(events, context.now));
}

function tryRule(context, [repeat], options) {
  const start = options.start ?? context.today;
  const event = createEvent({ title: 'try', start, repeat });
  context.print(describeRule(event.rule));
  printDates(context, nextOccurrences(event, start, numberOption(options, 'limit', DEFAULT_LIMIT)));
}

const COMMANDS = {
  add: { run: add, words: [1, 1], options: ['start', 'repeat', 'at', 'minutes'] },
  list: { run: list, words: [0, 0], options: [] },
  show: { run: show, words: [1, 1], options: [] },
  dates: { run: dates, words: [1, 1], options: ['from', 'to', 'limit'] },
  agenda: { run: showAgenda, words: [0, 0], options: ['from', 'to', 'days'] },
  skip: { run: changing(skipDate, (date) => `skipped ${date}`), words: [2, 2], options: [] },
  move: { run: changing(moveDate, (from, to) => `moved ${from} to ${to}`), words: [3, 3], options: [] },
  extra: { run: changing(addDate, (date) => `added ${date}`), words: [2, 2], options: [] },
  restore: { run: changing(restoreDate, (date) => `restored ${date}`), words: [2, 2], options: [] },
  remove: { run: remove, words: [1, 1], options: [] },
  export: { run: exportEvents, words: [0, Infinity], options: [] },
  try: { run: tryRule, words: [1, 1], options: ['start', 'limit'] },
};

/** Run one command and return the exit code. */
function run(args, { env, now, out, err }) {
  try {
    const wantsHelp = args.length === 0 || args[0] === '--help' || args[0] === '-h';
    const parsed = parseArgs(wantsHelp ? ['help'] : args);
    const command = parsed.words.shift();
    if (command === 'help') {
      out(fs.readFileSync(HELP_FILE, 'utf8'));
      return 0;
    }
    if (command === undefined) throw new UsageError('no command given');
    if (!Object.hasOwn(COMMANDS, command)) throw new UsageError(`there is no command "${command}"`);
    const spec = COMMANDS[command];
    checkArgs(command, parsed, spec);
    const file = parsed.options.file || env.REPCAL_FILE || 'calendar.json';
    const context = {
      file,
      now,
      out,
      today: localDate(now),
      print: (line) => out(`${line}\n`),
      load: () => store.loadCalendar(file),
      save: (calendar) => store.saveCalendar(file, calendar),
    };
    spec.run(context, parsed.words, parsed.options);
    return 0;
  } catch (error) {
    if (!(error instanceof RepcalError)) throw error;
    err(`repcal: ${error.message}\n`);
    if (!(error instanceof UsageError)) return 1;
    err('Run "repcal help" for the commands.\n');
    return 2;
  }
}

module.exports = { run };

import { UserError } from './util.js';

const MARK = /^---\s*$/;
const LISTS = new Set(['tags', 'aliases']);

function unquote(value) {
  const quoted = /^(["'])(.*)\1$/.exec(value);
  return quoted ? quoted[2] : value;
}

/** "a, b" and "[a, b]" both give ["a", "b"]. Items in quotes can hold commas. */
export function parseList(value = '') {
  const items = value.replace(/^\[(.*)\]$/, '$1').match(/"[^"]*"|'[^']*'|[^,\s][^,]*/g) ?? [];
  return items.map((item) => unquote(item.trim())).filter((item) => item !== '');
}

function checkDate(value, file) {
  const day = new Date(`${value}T00:00:00Z`);
  const real = /^\d{4}-\d{2}-\d{2}$/.test(value)
    && !Number.isNaN(day.getTime())
    && day.toISOString().startsWith(value);
  if (!real) throw new UserError(`${file}: "${value}" is not a date like 2024-03-31`);
  return value;
}

/**
 * Splits a note into its fields and its text. A note without a closing
 * mark has no fields: its first line is a rule.
 */
export function parseFrontMatter(source, file) {
  const lines = source.split('\n');
  const end = MARK.test(lines[0]) ? lines.findIndex((line, i) => i > 0 && MARK.test(line)) : -1;
  if (end === -1) return { fields: {}, body: source };

  const fields = {};
  for (let i = 1; i < end; i += 1) {
    const line = lines[i].trim();
    if (line === '' || line.startsWith('#')) continue;
    if (!/^[\w-]+\s*:/.test(line)) {
      throw new UserError(`${file}:${i + 1}: expected "name: value"`);
    }
    const colon = line.indexOf(':');
    const field = line.slice(0, colon).trim().toLowerCase();
    const value = line.slice(colon + 1).trim();
    fields[field] = LISTS.has(field) ? value : unquote(value);
  }
  if (fields.date) checkDate(fields.date, file);
  return { fields, body: lines.slice(end + 1).join('\n') };
}

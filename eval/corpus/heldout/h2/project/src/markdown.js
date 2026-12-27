import path from 'node:path';
import { escapeHtml, slugify, uniqueNames } from './util.js';

export const CODE_SPAN = /(?<!`)(?<ticks>`+)(?!`)(?<code>.+?)(?<!`)\k<ticks>(?!`)/;
export const WIKI_LINK = /\[\[(?<name>[^[\]|\n]+)(?:\|(?<label>[^[\]\n]+))?\]\]/;

const TARGET = '(?:[^()\\[\\]\\s]|\\([^()\\[\\]\\s]*\\))+';
const IMAGE = new RegExp(`!\\[(?<alt>[^\\[\\]\\n]*)\\]\\((?<src>${TARGET})\\)`);
const LINK = new RegExp(`\\[(?<text>[^\\[\\]\\n]+)\\]\\((?<href>${TARGET})\\)`);
const STRONG = /\*\*(?=\S)(?<strong>(?:`[^`\n]+`|\*(?!\*(?!\*))|[^*`\n])+?)(?<=\S)\*\*(?!\*)/;
const EMPHASIS = /\*(?=\S)(?<em>(?:`[^`\n]+`|[^*`\n])+)(?<=\S)\*(?!\*)/;
const INLINE = new RegExp(
  [CODE_SPAN, WIKI_LINK, IMAGE, LINK, STRONG, EMPHASIS].map((part) => part.source).join('|'),
  'g',
);

const HEADING = /^(#{1,6})\s+(\S.*?)(?:\s+#+)?\s*$/;
const RULE = /^(?:-{3,}|\*{3,})\s*$/;
const QUOTE = /^>\s?/;
const BULLET = /^[-*]\s+(\S.*)$/;
const NUMBER = /^(\d{1,9})[.)]\s+(\S.*)$/;
const FENCE = /^```([^`]*)$/;
const FENCE_END = /^```\s*$/;

/** Splits text into runs of ordinary lines and fenced code. */
export function splitFences(body) {
  const parts = [];
  let current = { code: false, lines: [] };
  for (const line of body.split('\n')) {
    const opens = !current.code && FENCE.exec(line);
    if (opens) {
      parts.push(current);
      current = { code: true, language: opens[1].trim().split(/\s+/)[0], lines: [] };
    } else if (current.code && FENCE_END.test(line)) {
      parts.push(current);
      current = { code: false, lines: [] };
    } else {
      current.lines.push(line);
    }
  }
  parts.push(current);
  return parts;
}

/**
 * The URL for a link or image target, or null for a scheme we don't link to.
 * Relative targets are files next to the note, which end up at the same path
 * below the base.
 */
export function targetUrl(target, notePath, base) {
  if (/^[a-z][a-z0-9+.-]*:/i.test(target)) {
    return /^(?:https?|mailto|tel):/i.test(target) ? target : null;
  }
  if (/^[/#?]/.test(target)) return target;
  const [, file, rest] = /^([^?#]*)(.*)$/.exec(target);
  const folder = path.posix.dirname(notePath).split('/').map(encodeURIComponent).join('/');
  return `${base}${path.posix.join('/', folder, file).slice(1)}${rest}`;
}

/**
 * Renders the text of a note. `resolve` turns the name in a [[link]] into a
 * URL, or null when there is no such note.
 */
export function renderMarkdown(body, { notePath, base, resolve }) {
  const headings = [];
  const uniqueId = uniqueNames();

  const token = (found) => {
    if (found.code !== undefined) return `<code>${escapeHtml(found.code.trim() || found.code)}</code>`;
    if (found.name !== undefined) {
      const label = escapeHtml((found.label ?? found.name).trim());
      const url = resolve(found.name);
      return url === null
        ? `<span class="missing">${label}</span>`
        : `<a href="${escapeHtml(url)}">${label}</a>`;
    }
    if (found.src !== undefined) {
      const url = targetUrl(found.src, notePath, base);
      const alt = escapeHtml(found.alt);
      return url === null ? alt : `<img src="${escapeHtml(url)}" alt="${alt}">`;
    }
    if (found.href !== undefined) {
      const url = targetUrl(found.href, notePath, base);
      const text = inline(found.text);
      return url === null ? text : `<a href="${escapeHtml(url)}">${text}</a>`;
    }
    if (found.strong !== undefined) return `<strong>${inline(found.strong)}</strong>`;
    return `<em>${inline(found.em)}</em>`;
  };

  const inline = (text) => {
    let html = '';
    let at = 0;
    for (const match of text.matchAll(INLINE)) {
      html += escapeHtml(text.slice(at, match.index)) + token(match.groups);
      at = match.index + match[0].length;
    }
    return html + escapeHtml(text.slice(at));
  };

  const heading = ([, marks, text]) => {
    const html = inline(text);
    const plain = html.replace(/<[^>]*>/g, '');
    const id = uniqueId(slugify(plain.replace(/&#?\w+;/g, ' ')) || 'section');
    headings.push({ level: marks.length, id, text: plain });
    return `<h${marks.length} id="${escapeHtml(id)}">${html}</h${marks.length}>`;
  };

  const blocks = (lines) => {
    const html = [];
    let i = 0;

    /** Takes list items; indented lines carry an item on. */
    const items = (pattern) => {
      const taken = [];
      for (; i < lines.length; i += 1) {
        const item = !RULE.test(lines[i]) && pattern.exec(lines[i]);
        if (item) taken.push(item.at(-1).trim());
        else if (/^\s{2,}\S/.test(lines[i])) taken.push(`${taken.pop()}\n${lines[i].trim()}`);
        else break;
      }
      return taken.map((text) => `<li>${inline(text)}</li>`).join('\n');
    };

    while (i < lines.length) {
      const line = lines[i];
      if (line.trim() === '') {
        i += 1;
      } else if (HEADING.test(line)) {
        html.push(heading(HEADING.exec(line)));
        i += 1;
      } else if (RULE.test(line)) {
        html.push('<hr>');
        i += 1;
      } else if (QUOTE.test(line)) {
        const quoted = [];
        for (; i < lines.length && QUOTE.test(lines[i]); i += 1) quoted.push(lines[i].replace(QUOTE, ''));
        html.push(`<blockquote>\n${blocks(quoted)}\n</blockquote>`);
      } else if (BULLET.test(line)) {
        html.push(`<ul>\n${items(BULLET)}\n</ul>`);
      } else if (NUMBER.test(line)) {
        const first = Number(NUMBER.exec(line)[1]);
        html.push(`<ol${first === 1 ? '' : ` start="${first}"`}>\n${items(NUMBER)}\n</ol>`);
      } else {
        const text = [];
        do {
          text.push(lines[i].trim());
          i += 1;
        } while (i < lines.length && lines[i].trim() !== '' && !endsParagraph(lines[i]));
        html.push(`<p>${inline(text.join('\n'))}</p>`);
      }
    }
    return html.join('\n');
  };

  const html = splitFences(body).map((part) => {
    if (!part.code) return blocks(part.lines);
    const language = part.language ? ` class="language-${escapeHtml(part.language)}"` : '';
    return `<pre><code${language}>${escapeHtml(part.lines.join('\n'))}\n</code></pre>`;
  });
  return { html: html.filter(Boolean).join('\n'), headings };
}

function endsParagraph(line) {
  return [HEADING, RULE, QUOTE, BULLET].some((pattern) => pattern.test(line))
    || NUMBER.exec(line)?.[1] === '1';
}

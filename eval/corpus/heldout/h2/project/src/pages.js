import { renderMarkdown } from './markdown.js';
import { escapeHtml, pageUrl } from './util.js';

export const STYLE = `body { max-width: 42rem; margin: 2rem auto; padding: 0 1rem; font: 1rem/1.6 system-ui, sans-serif; }
pre { overflow-x: auto; padding: 0.75rem; background: #f4f4f2; }
blockquote { margin-left: 0; padding-left: 1rem; border-left: 3px solid #ccc; }
img { max-width: 100%; }
.missing { color: #a33; border-bottom: 1px dashed; }
.meta, .summary { color: #666; }
.contents .level-3 { margin-left: 1rem; }
`;

function layout({ title, config, main }) {
  return `<!doctype html>
<html lang="${config.language}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${escapeHtml(title)}</title>
<link rel="stylesheet" href="${escapeHtml(config.base)}style.css">
</head>
<body>
${main}
</body>
</html>
`;
}

const tagId = (tag) => `tag-${tag}`;

function noteLink(note, config) {
  return `<a href="${escapeHtml(pageUrl(config.base, note.address))}">${escapeHtml(note.title)}</a>`;
}

function metaLine(note, config) {
  const parts = [];
  if (note.date) parts.push(`<time>${note.date}</time>`);
  for (const tag of note.tags) {
    const href = `${config.base}#${encodeURIComponent(tagId(tag))}`;
    parts.push(`<a href="${escapeHtml(href)}">#${escapeHtml(tag)}</a>`);
  }
  return parts.length ? `<p class="meta">${parts.join(' ')}</p>` : '';
}

/** A list of the second and third level headings, for longer notes. */
function contentsList(headings, config) {
  const listed = headings.filter(({ level }) => level === 2 || level === 3);
  if (config.contents === 0 || listed.length < config.contents) return '';
  const items = listed.map(({ level, id, text }) => (
    `<li class="level-${level}"><a href="#${encodeURIComponent(id)}">${text}</a></li>`
  ));
  return `<nav class="contents">\n<ul>\n${items.join('\n')}\n</ul>\n</nav>`;
}

function backlinks(notes, config) {
  if (notes.length === 0) return '';
  const items = notes.map((note) => `<li>${noteLink(note, config)}</li>`);
  return `<aside class="backlinks">\n<h2>Linked from</h2>\n<ul>\n${items.join('\n')}\n</ul>\n</aside>`;
}

export function notePage(note, { config, graph }) {
  const { html, headings } = renderMarkdown(note.body, {
    notePath: note.path,
    base: config.base,
    resolve: (name) => {
      const target = graph.find(name);
      return target && pageUrl(config.base, target.address);
    },
  });
  const main = [
    `<nav><a href="${escapeHtml(config.base)}">${escapeHtml(config.title)}</a></nav>`,
    `<h1>${escapeHtml(note.title)}</h1>`,
    metaLine(note, config),
    contentsList(headings, config),
    html,
    backlinks(graph.incoming.get(note), config),
  ];
  return layout({
    title: `${note.title} - ${config.title}`,
    config,
    main: main.filter(Boolean).join('\n'),
  });
}

const byTitle = (a, b) => a.title.localeCompare(b.title, 'en') || (a.path < b.path ? -1 : 1);

function byDate(a, b) {
  if (a.date === b.date) return byTitle(a, b);
  return (a.date ?? '') < (b.date ?? '') ? 1 : -1;
}

export function indexPage(notes, config) {
  const sorted = [...notes].sort(config.order === 'title' ? byTitle : byDate);
  const list = (some) => {
    const items = some.map((note) => {
      const date = note.date ? ` <time>${note.date}</time>` : '';
      const summary = note.summary ? ` <span class="summary">${escapeHtml(note.summary)}</span>` : '';
      return `<li>${noteLink(note, config)}${date}${summary}</li>`;
    });
    return `<ul>\n${items.join('\n')}\n</ul>`;
  };
  const tags = [...new Set(notes.flatMap((note) => note.tags))].sort((a, b) => a.localeCompare(b, 'en'));
  const main = [`<h1>${escapeHtml(config.title)}</h1>`, list(sorted)];
  for (const tag of tags) {
    main.push(`<h2 id="${escapeHtml(tagId(tag))}">#${escapeHtml(tag)}</h2>`);
    main.push(list(sorted.filter((note) => note.tags.includes(tag))));
  }
  return layout({ title: config.title, config, main: main.join('\n') });
}

export function redirectPage(url) {
  const safe = escapeHtml(url);
  return `<!doctype html>
<meta charset="utf-8">
<title>Moved</title>
<meta http-equiv="refresh" content="0; url=${safe}">
<link rel="canonical" href="${safe}">
<p>This page has moved to <a href="${safe}">${safe}</a>.</p>
`;
}

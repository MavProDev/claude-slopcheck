import assert from 'node:assert/strict';
import { test } from 'node:test';
import { parseFrontMatter, parseList } from '../src/frontmatter.js';
import { linkGraph, linkNames } from '../src/links.js';
import { renderMarkdown } from '../src/markdown.js';
import { parseNote } from '../src/notes.js';
import { slugify } from '../src/util.js';

const render = (body, notePath = 'a.md') => renderMarkdown(body, {
  notePath,
  base: '/',
  resolve: (name) => (name === 'Known' ? '/known/' : null),
}).html;

test('fields are read and the text follows', () => {
  const { fields, body } = parseFrontMatter('---\n# note\nTitle: "Beds"\ntags: a, b\n---\nText', 'x.md');
  assert.deepEqual(fields, { title: 'Beds', tags: 'a, b' });
  assert.equal(body, 'Text');
  assert.equal(parseFrontMatter('---\nText', 'x.md').body, '---\nText');
});

test('lists come with or without brackets and quotes', () => {
  assert.deepEqual(parseList('a b, c,'), ['a b', 'c']);
  assert.deepEqual(parseList('["a, b", \'c\', d]'), ['a, b', 'c', 'd']);
  assert.deepEqual(parseNote('a.md', '---\ntags: "Big Bed", "food"\n---\n').tags, ['big-bed', 'food']);
});

test('mistakes in the fields are reported', () => {
  assert.throws(() => parseFrontMatter('---\nno field\n---\n', 'x.md'), /x\.md:2/);
  assert.throws(() => parseFrontMatter('---\ndate: 2023-02-30\n---\n', 'x.md'), /not a date/);
});

test('the title comes from the field, the heading or the file name', () => {
  assert.equal(parseNote('a/My note.md', 'Text').title, 'My note');
  const note = parseNote('a.md', '\r\n# From text\r\n\r\nMore');
  assert.equal(note.title, 'From text');
  assert.equal(note.body, '\nMore');
  assert.equal(parseNote('a.md', '---\ntitle: Field\n---\n# Text').title, 'Field');
});

test('slugs drop accents and keep other alphabets', () => {
  assert.equal(slugify('  Crème Brûlée & co. '), 'creme-brulee-co');
  assert.equal(slugify('Привет, мир'), 'привет-мир');
});

test('inline marks', () => {
  assert.equal(render('**a *b*** and `x < *y*`'), '<p><strong>a <em>b</em></strong> and <code>x &lt; *y*</code></p>');
  assert.equal(render('2 * 3 * 4 <b>'), '<p>2 * 3 * 4 &lt;b&gt;</p>');
  assert.equal(render('[w](https://e.org/a_(b)?x&y)'), '<p><a href="https://e.org/a_(b)?x&amp;y">w</a></p>');
  assert.equal(render('[x](javascript:run)'), '<p>x</p>');
  assert.equal(render('[f](../f.pdf#p2)', 'my dir/sub/a.md'), '<p><a href="/my%20dir/f.pdf#p2">f</a></p>');
});

test('links to notes', () => {
  assert.equal(render('[[Known|this]]'), '<p><a href="/known/">this</a></p>');
  assert.equal(render('[[Other]]'), '<p><span class="missing">Other</span></p>');
  assert.equal(render('`[[Known]]`'), '<p><code>[[Known]]</code></p>');
});

test('blocks', () => {
  assert.equal(render('- a\n  b\n- c\n\n3. d'), '<ul>\n<li>a\nb</li>\n<li>c</li>\n</ul>\n<ol start="3">\n<li>d</li>\n</ol>');
  assert.equal(render('> # Q\n> t\n---'), '<blockquote>\n<h1 id="q">Q</h1>\n<p>t</p>\n</blockquote>\n<hr>');
  assert.equal(render('```js\n# <x>\n```\nafter'), '<pre><code class="language-js"># &lt;x&gt;\n</code></pre>\n<p>after</p>');
  assert.equal(render('## Same\n## Same'), '<h2 id="same">Same</h2>\n<h2 id="same-2">Same</h2>');
});

test('link names skip fenced code', () => {
  assert.deepEqual(linkNames('[[One]] and [[ Two |2]]\n```\n[[Three]]\n```\n[[Four]]'), ['One', 'Two', 'Four']);
});

test('notes are found by path, file name and title', () => {
  const notes = [
    parseNote('a/plan.md', '# First'),
    parseNote('b/plan.md', '# Second\n[[PLAN]] [[b/plan]] [[first]] [[nowhere]]'),
  ];
  const { outgoing, incoming, broken } = linkGraph(notes);
  assert.deepEqual(outgoing.get(notes[1]).map(({ target }) => target?.path), ['a/plan.md', 'b/plan.md', 'a/plan.md', undefined]);
  assert.deepEqual(incoming.get(notes[0]), [notes[1]]);
  assert.deepEqual(incoming.get(notes[1]), []);
  assert.deepEqual(broken.map(({ name }) => name), ['nowhere']);
});
